import asyncio
import json
from unittest.mock import AsyncMock

import httpx
import pytest

import telespot


QUERY = 'site:example.org "8885551212" 北京'
RESULT = {'title': 'Listing', 'url': 'https://example.org/listing', 'snippet': 'Contact'}


@pytest.mark.parametrize('asynchronous', [False, True])
def test_monid_search_with_no_brave_key(monkeypatch, asynchronous):
    monkeypatch.setenv('MONID_API_KEY', 'test-key')
    monkeypatch.setattr(telespot, 'search_duckduckgo_api', AsyncMock(return_value=[]))
    monkeypatch.setattr(telespot.asyncio, 'sleep', AsyncMock())
    output = {'results': [{
        'title': RESULT['title'], 'link': RESULT['url'], 'snippet': RESULT['snippet'],
    }]}
    requests = []

    def respond(request):
        requests.append((request.method, str(request.url)))
        assert request.headers['Authorization'] == 'Bearer test-key'
        assert 'X-Subscription-Token' not in request.headers
        if request.method == 'POST':
            assert request.headers['Content-Type'] == 'application/json; charset=utf-8'
            assert '北京'.encode() in request.content
            assert json.loads(request.content) == {
                'provider': 'search1api',
                'endpoint': '/search',
                'input': {'body': {'query': QUERY, 'max_results': 10}},
            }
            if asynchronous:
                return httpx.Response(202, json={'runId': 'test-run'})
        return httpx.Response(200, json={'status': 'COMPLETED', 'output': output})

    async def search():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            run = telespot.SearchRun(client, 'balanced')
            keys = dict.fromkeys(('google_key', 'google_cse', 'brave_key', 'dehashed_key'), '')
            return await telespot.search_one_format(run, 1, 1, '8885551212', QUERY, keys, False)

    assert asyncio.run(search()) == ('8885551212', [{**RESULT, 'source': 'Monid'}])
    expected = [('POST', 'https://api.monid.ai/v1/run')]
    if asynchronous:
        expected.append(('GET', 'https://api.monid.ai/v1/runs/test-run'))
    assert requests == expected


@pytest.mark.parametrize('monid', [False, True])
def test_search_provider_error(monkeypatch, capsys, monid):
    monkeypatch.delenv('MONID_API_KEY', raising=False)
    if monid:
        monkeypatch.setenv('MONID_API_KEY', 'test-key')

    def respond(request):
        error = {'message': 'No match'}
        if monid:
            assert request.url.path == '/v1/run'
            return httpx.Response(200, json={
                'status': 'COMPLETED',
                'providerResponse': {'httpStatus': 404, 'error': error},
            })
        assert request.url.path == '/res/v1/web/search'
        return httpx.Response(404, json={'error': error})

    async def search():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            run = telespot.SearchRun(client, 'balanced')
            return await telespot.search_brave_api(run, QUERY, 'brave-key')

    assert asyncio.run(search()) == []
    assert 'Brave API error 404: No match' in capsys.readouterr().out


def test_brave_search_without_monid(monkeypatch):
    monkeypatch.delenv('MONID_API_KEY', raising=False)

    def respond(request):
        assert request.method == 'GET'
        assert request.url.host == 'api.search.brave.com'
        assert request.url.params == httpx.QueryParams({'q': QUERY, 'count': 10})
        assert request.headers['X-Subscription-Token'] == 'brave-key'
        return httpx.Response(200, json={'web': {'results': [{
            'title': RESULT['title'], 'url': RESULT['url'], 'description': RESULT['snippet'],
        }]}})

    async def search():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            run = telespot.SearchRun(client, 'balanced')
            return await telespot.search_brave_api(run, QUERY, 'brave-key')

    assert asyncio.run(search()) == [{**RESULT, 'source': 'Brave'}]
