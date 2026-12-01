"""
Bot-challenge detection and header merging for telespot.

Request fingerprints (TLS, HTTP/2, headers) come from curl_cffi's Chrome
impersonation in telespot.py; nothing here generates headers.
"""

# Phrases that only appear on real bot-challenge / captcha pages.
#
# Earlier versions also matched generic words such as "blocked", "forbidden",
# "access denied", "security check" and "please verify". Those words show up
# in ordinary search results for phone numbers all the time ("Blocked 12
# times", "Access denied to this listing", ...), which made the tool treat
# perfectly good result pages as captchas, back off for many seconds and then
# drop the results entirely. Keep this list specific.
CAPTCHA_INDICATORS = [
    "captcha",
    "recaptcha",
    "hcaptcha",
    "challenge-platform",
    "cf-challenge",
    "cf-browser-verification",
    "are you a robot",
    "verify you are human",
    "unusual traffic from your computer",
    "automated queries",
    # DuckDuckGo "anomaly" page (served with HTTP 202 to suspected bots)
    "bots use duckduckgo too",
    "complete the following challenge",
    "anomaly-modal",
    "anomaly_modal",
]

# Only the first part of a page is scanned. Challenge pages are small and put
# their message at the top; large result pages carry user-generated snippets
# further down that we must not match against.
_BODY_SCAN_LIMIT = 24_000



def merge_headers(fresh, caller_headers):
    """Merge a fresh fingerprint under caller-supplied headers.

    Caller headers win, so authentication headers (Brave subscription token,
    Dehashed API key, ...) survive a retry that regenerates the fingerprint.
    """
    merged = dict(fresh)
    merged.update(caller_headers or {})
    return merged


def is_bot_challenge_page(text):
    """Return True if ``text`` looks like a captcha / bot-challenge page."""
    try:
        body = text[:_BODY_SCAN_LIMIT].lower()
    except Exception:
        return False
    return any(indicator in body for indicator in CAPTCHA_INDICATORS)


def detect_captcha(response, api_mode=False):
    """Return True if the response appears to be a captcha/block page.

    ``api_mode`` should be True for JSON API endpoints (Google CSE, Brave,
    Dehashed). For those, a 403 is an
    authentication / quota error that the caller must report, not a captcha
    to retry, and the body is never scanned for challenge phrases because it
    is data, not a page.
    """

    status = getattr(response, "status_code", None)

    if status in (429, 503):
        return True

    if status == 403 and not api_mode:
        return True

    if api_mode:
        return False

    try:
        content_type = response.headers.get("Content-Type", "")
        if "application/json" in content_type or "javascript" in content_type:
            return False
    except Exception:
        # If headers aren't accessible, fall back to body scan.
        pass

    try:
        return is_bot_challenge_page(response.text)
    except Exception:
        return False
