from __future__ import annotations

from typing import Any, Dict, List
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# Query parameters that only track the click, never change the page.
_TRACKING_PARAMS = {"msockid", "fbclid", "gclid"}


def _is_tracking_param(name: str) -> bool:
    name = name.lower()
    return name in _TRACKING_PARAMS or name.startswith("utm_")


def _normalize_url(url: str) -> str:
    """Comparison key for a URL: no fragment, no tracking params, no trailing slash."""
    url = (url or "").strip()
    if not url:
        return ""
    try:
        parts = urlsplit(url)
        query = urlencode(
            [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not _is_tracking_param(k)]
        )
        path = parts.path.rstrip("/")
        url = urlunsplit((parts.scheme, parts.netloc, path, query, ""))
    except ValueError:
        url = url.split("#", 1)[0]
    return url.rstrip("/").lower()


def deduplicate_results_list(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Remove duplicate results by URL from a flat result list."""

    seen_urls = set()
    unique: List[Dict[str, Any]] = []

    for result in results:
        url = _normalize_url(result.get("url", ""))
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique.append(result)
        elif not url:
            unique.append(result)

    return unique


def deduplicate_results_dict(all_results: Dict[str, List[Dict[str, Any]]]) -> Dict[str, List[Dict[str, Any]]]:
    """Remove duplicate results across format groups by URL."""

    seen_urls = set()
    deduped: Dict[str, List[Dict[str, Any]]] = {}

    for fmt, results in all_results.items():
        unique_results: List[Dict[str, Any]] = []
        for result in results:
            url = _normalize_url(result.get("url", ""))
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(result)
            elif not url:
                unique_results.append(result)
        deduped[fmt] = unique_results

    return deduped

