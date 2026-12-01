"""Proxy support for telespot-ng.

Search engines challenge datacenter / VPS IP ranges (DuckDuckGo answers them
with its HTTP 202 "anomaly" page no matter how the request is shaped). Routing
the scraped engines through a residential proxy is what clears that.

Nothing here ships a proxy. The user supplies one, in priority order:

  1. ``-P/--proxy-file FILE``           one proxy per line
  2. ``TELESPOT_PROXY`` env variable    a proxy URL, or a path to a proxy file

Accepted line formats (same as user-scanner's ``-P`` files):

  http://user:pass@host:port      socks5://host:port      user:pass@host:port
  host:port                       host:port:user:pass

Blank lines and lines starting with ``#`` are ignored.
"""

import asyncio
import itertools
import os
import re

PROXY_ENV = "TELESPOT_PROXY"

# A tiny, neutral endpoint that answers 204 with no body: cheap to fetch
# through a metered residential proxy and says nothing about the search.
VALIDATE_URL = "https://www.gstatic.com/generate_204"

_SCHEME_RE = re.compile(r"^[a-z0-9+]+://", re.I)


def parse_proxy_line(line):
    """Normalise one proxy line to a URL curl understands, or None."""
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    if _SCHEME_RE.match(line):
        return line
    if "@" in line:
        return f"http://{line}"
    parts = line.split(":")
    if len(parts) == 4:
        host, port, user, password = parts
        return f"http://{user}:{password}@{host}:{port}"
    if len(parts) == 2:
        return f"http://{line}"
    return None


def load_proxy_file(path):
    with open(os.path.expanduser(path), encoding="utf-8") as fh:
        return [p for p in (parse_proxy_line(l) for l in fh) if p]


def resolve_proxies(proxy_file=None, env=None):
    """Return (proxies, source_label). Empty list means run direct."""
    env = os.environ if env is None else env
    if proxy_file:
        return load_proxy_file(proxy_file), "--proxy-file"
    value = (env.get(PROXY_ENV) or "").strip()
    if not value:
        return [], None
    if os.path.isfile(os.path.expanduser(value)):
        return load_proxy_file(value), PROXY_ENV
    parsed = parse_proxy_line(value)
    return ([parsed] if parsed else []), PROXY_ENV


def mask_proxy(url):
    """scheme://host:port with credentials hidden, safe to print or save."""
    return re.sub(r"//[^@/]*@", "//***@", url)


class ProxyPool:
    """Round-robin over the configured proxies.

    A rotating residential gateway hands out a new exit IP per connection, so
    even a single-entry pool rotates as long as callers open new connections
    when they need a new identity (see request_with_retry).
    """

    def __init__(self, proxies):
        self.proxies = list(proxies)
        self._cycle = itertools.cycle(self.proxies) if self.proxies else None

    def __bool__(self):
        return bool(self.proxies)

    def __len__(self):
        return len(self.proxies)

    def next(self):
        return next(self._cycle) if self._cycle else None


async def validate_proxies(proxies, timeout=15, concurrency=10):
    """Return the proxies that complete a TLS request end to end."""
    from curl_cffi.requests import AsyncSession

    sem = asyncio.Semaphore(concurrency)

    async def check(proxy):
        async with sem:
            try:
                async with AsyncSession(impersonate="chrome") as s:
                    r = await s.get(VALIDATE_URL, proxy=proxy, timeout=timeout)
                return proxy if r.status_code in (200, 204) else None
            except Exception:
                return None

    results = await asyncio.gather(*(check(p) for p in proxies))
    return [p for p in results if p]
