"""
Shared utilities for `telespot.py` (and the `telespotx.py` shim).

This package is intentionally small and dependency-free; the HTTP client
(curl_cffi) lives in telespot.py.
"""

from .colors import Colors
from .config import read_simple_kv_config, resolve_config_path
from .dedupe import deduplicate_results_dict, deduplicate_results_list
from .http_fingerprint import (
    CAPTCHA_INDICATORS,
    detect_captcha,
    is_bot_challenge_page,
    merge_headers,
)
from .patterns import (
    US_STATES,
    extract_emails,
    extract_locations,
    extract_names,
    extract_usernames,
)

__all__ = [
    "Colors",
    "CAPTCHA_INDICATORS",
    "US_STATES",
    "deduplicate_results_dict",
    "deduplicate_results_list",
    "detect_captcha",
    "extract_emails",
    "extract_locations",
    "extract_names",
    "extract_usernames",
    "is_bot_challenge_page",
    "merge_headers",
    "read_simple_kv_config",
    "resolve_config_path",
]
