"""
Pattern extraction (names, locations, usernames, emails) for telespot.py.

Names drop whole-phrase noise ("Contact Us", "Area Code") and street names;
states match on word boundaries, longest first; DC spellings fold into one
location; a ZIP counts only right after a state.
"""

from __future__ import annotations

import re
from typing import Dict, List

US_STATES = {
    'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas',
    'CA': 'California', 'CO': 'Colorado', 'CT': 'Connecticut', 'DE': 'Delaware',
    'FL': 'Florida', 'GA': 'Georgia', 'HI': 'Hawaii', 'ID': 'Idaho',
    'IL': 'Illinois', 'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas',
    'KY': 'Kentucky', 'LA': 'Louisiana', 'ME': 'Maine', 'MD': 'Maryland',
    'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota', 'MS': 'Mississippi',
    'MO': 'Missouri', 'MT': 'Montana', 'NE': 'Nebraska', 'NV': 'Nevada',
    'NH': 'New Hampshire', 'NJ': 'New Jersey', 'NM': 'New Mexico', 'NY': 'New York',
    'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio', 'OK': 'Oklahoma',
    'OR': 'Oregon', 'PA': 'Pennsylvania', 'RI': 'Rhode Island', 'SC': 'South Carolina',
    'SD': 'South Dakota', 'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah',
    'VT': 'Vermont', 'VA': 'Virginia', 'WA': 'Washington', 'WV': 'West Virginia',
    'WI': 'Wisconsin', 'WY': 'Wyoming', 'DC': 'District of Columbia'
}

# Single words that are never part of a person's name in search snippets.
# A candidate is dropped when any of its words is one of these.
_NAME_NOISE_WORDS = {
    'phone', 'number', 'numbers', 'call', 'calls', 'caller', 'contact',
    'email', 'address', 'street', 'avenue', 'road', 'city', 'state',
    'country', 'county', 'the', 'this', 'that', 'search', 'results',
    'view', 'more', 'less', 'show', 'hide', 'google', 'bing', 'yahoo',
    'facebook', 'twitter', 'instagram', 'linkedin', 'best', 'top', 'free',
    'online', 'reviews', 'review', 'about', 'home', 'business', 'service',
    'services', 'company', 'companies', 'department', 'office', 'privacy',
    'policy', 'terms', 'report', 'lookup', 'reverse', 'directory',
}

# Whole two/three-word phrases that look like names but are not. Compared
# against the full candidate (case-insensitive), never against parts of it.
_NAME_NOISE_PHRASES = {
    'united states', 'new york', 'los angeles', 'san francisco',
    'true people', 'white pages', 'whitepages run', 'fast people',
    'people search', 'phone number', 'reverse phone', 'phone lookup',
    'cell phone', 'contact us', 'about us', 'sign in', 'log in',
    'sign up', 'learn more', 'read more', 'see more', 'click here',
    'merry christmas', 'happy holidays', 'happy new year', 'thank you',
    'area code', 'zip code', 'customer service', 'customer support',
    'fish department', 'fire department', 'police department',
    'real estate', 'social media', 'background check', 'public records',
    'best match', 'last updated', 'all rights reserved', 'rights reserved',
    'terms of use', 'privacy policy', 'get started', 'full name',
    'current address', 'past addresses', 'related people', 'possible relatives',
    'spam calls', 'robo calls', 'unknown caller', 'no results',
}

_STREET_SUFFIXES = (
    r'Avenue|Ave|Street|St|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln|Way|'
    r'Place|Pl|Court|Ct|Highway|Hwy|Parkway|Pkwy|Terrace|Circle|Square|Sq|Pike|Turnpike'
)
_NOT_A_STREET = r'(?!\s+(?:' + _STREET_SUFFIXES + r')\b)'

# Runs of capitalized words on one line; split into names by _clean_segments.
_NAME_RUN_PATTERN = re.compile(r'\b([A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+)+)\b')
_STREET_NAME_PATTERN = re.compile(r'\s(?:' + _STREET_SUFFIXES + r')$')
_USERNAME_AT_PATTERN = re.compile(r'@([A-Za-z0-9_]{3,20})')
_USERNAME_URL_PATTERN = re.compile(
    r'(?:facebook|twitter|instagram|linkedin)\.com/([A-Za-z0-9_.-]{3,30})',
    re.IGNORECASE,
)
_EMAIL_PATTERN = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')

# DC is spelled many ways; every variant counts as one location.
_DC_CANONICAL = 'Washington, DC'
_DC_PATTERN = re.compile(
    r'\bWashington,?\s+D\.?\s?C\b\.?|\bDistrict\s+of\s+Columbia\b|\bD\.C\.|\bDC\b'
)

# States other than DC (DC is handled by _DC_PATTERN). Full names are tried
# longest first, so "West Virginia" is one match, not also "Virginia".
_STATES_NO_DC = {k: v for k, v in US_STATES.items() if k != 'DC'}
_STATE_NAMES_ALT = '|'.join(
    re.escape(n) for n in sorted(_STATES_NO_DC.values(), key=len, reverse=True)
)
_STATE_ABBR_ALT = '|'.join(sorted(_STATES_NO_DC.keys()))

_STATE_NAME_PATTERN = re.compile(r'\b(' + _STATE_NAMES_ALT + r')\b' + _NOT_A_STREET)
_STATE_ABBR_PATTERN = re.compile(r'\b(' + _STATE_ABBR_ALT + r')\b' + _NOT_A_STREET)
_CITY_STATE_PATTERN = re.compile(
    r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?),?\s+(' + _STATE_ABBR_ALT + r')\b' + _NOT_A_STREET
)
# A ZIP counts only directly after a state abbreviation or name.
_ZIP_PATTERN = re.compile(
    r'(?:\b(?:' + _STATE_ABBR_ALT + r'|' + _STATE_NAMES_ALT
    + r'|D\.?C\.?|District\s+of\s+Columbia))\.?,?\s+(\d{5}(?:-\d{4})?)\b'
)
_USERNAME_EXCLUDED = {'search', 'profile', 'user', 'pages', 'groups', 'photos', 'videos'}


def _is_name_noise(candidate: str) -> bool:
    if candidate.lower() in _NAME_NOISE_PHRASES:
        return True
    if candidate in _STATES_NO_DC.values() or _STREET_NAME_PATTERN.search(candidate):
        return True
    return False


def _clean_segments(words: List[str]) -> List[List[str]]:
    """Split a run of capitalized words around noise words and noise phrases."""
    lowered = [w.lower() for w in words]
    noisy = [w in _NAME_NOISE_WORDS for w in lowered]
    # Whole-phrase matches mark every word of the phrase.
    for size in (4, 3, 2):
        for i in range(len(words) - size + 1):
            if ' '.join(lowered[i:i + size]) in _NAME_NOISE_PHRASES:
                for j in range(i, i + size):
                    noisy[j] = True
    segments, current = [], []
    for word, bad in zip(words, noisy):
        if bad:
            if current:
                segments.append(current)
            current = []
        else:
            current.append(word)
    if current:
        segments.append(current)
    return segments


def extract_names(text: str) -> List[str]:
    """Extract potential full names (2-3 capitalized words) from text."""
    names: List[str] = []
    for run in _NAME_RUN_PATTERN.findall(text):
        for segment in _clean_segments(run.split()):
            # Long runs are cut into 3-word chunks, as the old regex did.
            for i in range(0, len(segment), 3):
                chunk = segment[i:i + 3]
                if len(chunk) >= 2:
                    candidate = ' '.join(chunk)
                    if not _is_name_noise(candidate):
                        names.append(candidate)
    return names


def extract_locations(text: str) -> List[str]:
    """Extract potential US locations (states, City/State, full names, zips)."""
    locations: List[str] = []

    # ZIP codes, only when they follow a state (before DC variants are
    # folded away below).
    zips = _ZIP_PATTERN.findall(text)

    # DC variants -> one canonical entry each, then blank them out so
    # "Washington" / "DC" are not counted again as a state or City, ST.
    dc_hits = _DC_PATTERN.findall(text)
    locations.extend(_DC_CANONICAL for _ in dc_hits)
    text = _DC_PATTERN.sub(' ', text)

    # State abbreviations
    locations.extend(_STATE_ABBR_PATTERN.findall(text))

    # City, State combinations
    for city, state in _CITY_STATE_PATTERN.findall(text):
        locations.append(f"{city}, {state}")

    # Full state names (word boundaries, longest first, not street names)
    locations.extend(_STATE_NAME_PATTERN.findall(text))

    locations.extend(zips)

    # Every occurrence is returned (no de-duplication): callers count them
    # with Counter to rank locations and compute confidence. An earlier
    # version returned list(set(...)), which capped every count at 1 and
    # made the "mentioned N times" / consistency scoring meaningless.
    return locations


def extract_usernames(text: str) -> List[str]:
    """Extract potential usernames from text and social URLs (every occurrence)."""
    usernames: List[str] = []
    usernames.extend(_USERNAME_AT_PATTERN.findall(text))
    usernames.extend(_USERNAME_URL_PATTERN.findall(text))
    return [u for u in usernames if u.lower() not in _USERNAME_EXCLUDED]


def extract_emails(text: str) -> List[str]:
    """Extract email addresses from text (every occurrence)."""
    return _EMAIL_PATTERN.findall(text)
