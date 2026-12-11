"""License classifier.

Turns a free-form license string (as returned by a provider API) into a
structured :class:`~backend.licenses.catalog.LicenseDefinition` plus a
resolved group. Pure functions, no I/O — easy to unit-test and reused by the
ingestion pipeline.

The classifier never *guesses* a commercial-use verdict for ambiguous input:
anything it cannot map confidently becomes group ``D`` (Unknown) with
``commercial_use=None``.
"""
from __future__ import annotations

import re

from backend.licenses import catalog
from backend.licenses.catalog import LicenseDefinition


def _norm(raw: str) -> str:
    s = raw.strip().lower()
    s = s.replace("creative commons", "cc").replace("licence", "license")
    s = re.sub(r"[_\s]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s


# ordered (regex over normalized string, catalog key)
_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\bcc0\b|cc-zero|publicdomain|public-domain|zero"), "cc0-1.0"),
    (re.compile(r"\bcc-by-nc-sa\b|by-nc-sa"), "cc-by-nc-sa-4.0"),
    (re.compile(r"\bcc-by-nc-nd\b|by-nc-nd"), "cc-by-nc-nd-4.0"),
    (re.compile(r"\bcc-by-nc\b|by-nc\b|\bnc\b|noncommercial|non-commercial"), "cc-by-nc-4.0"),
    (re.compile(r"\bcc-by-sa\b|by-sa\b|share-alike|sharealike"), "cc-by-sa-4.0"),
    (re.compile(r"\bcc-by-nd\b|by-nd\b|no-?derivative"), "cc-by-nd-4.0"),
    (re.compile(r"\bcc-by\b|by-attribution|attribution"), "cc-by-4.0"),
    (re.compile(r"\bapache-?2|apache\b"), "apache-2.0"),
    (re.compile(r"\bmit\b"), "mit"),
    (re.compile(r"\bgpl-?3|gplv3\b"), "gpl-3.0"),
    (re.compile(r"\bgpl-?2|gplv2\b"), "gpl-2.0"),
    (re.compile(r"all-rights-reserved|proprietary|commercial-only|copyright"), "FORBIDDEN"),
]


# provider-specific aliases -> catalog key
_ALIASES = {
    "cc0": "cc0-1.0",
    "cc-0": "cc0-1.0",
    "cc-by": "cc-by-4.0",
    "creative-commons-attribution": "cc-by-4.0",
    "public-domain": "cc0-1.0",
    "publicdomain": "cc0-1.0",
}


def classify(raw_license: str | None, *, spdx_hint: str | None = None) -> LicenseDefinition:
    """Classify a raw license string. Returns a catalog definition.

    Group ``D`` (Unknown) is returned when the input is empty or unmatched.
    """
    for candidate in (spdx_hint, raw_license):
        if not candidate:
            continue
        norm = _norm(candidate)
        if not norm:
            continue
        if norm in _ALIASES:
            d = catalog.get(_ALIASES[norm])
            if d:
                return d
        if norm in catalog._LICENSES:  # exact key hit
            d = catalog.get(norm)
            if d:
                return d
        for pat, key in _PATTERNS:
            if pat.search(norm):
                if key == "FORBIDDEN":
                    return catalog.FORBIDDEN
                d = catalog.get(key)
                if d:
                    return d
    return catalog.UNKNOWN


def commercial_ready(definition: LicenseDefinition) -> bool:
    """True only when the license *affirmatively* permits commercial use."""
    return definition.commercial_use is True


def can_auto_download(definition: LicenseDefinition, *, provider_allows_download: bool) -> bool:
    """Collection policy gate for automatic import.

    * Group A/B: auto-download allowed (B only if provider permits) — B is
      stored but flagged non-commercial.
    * Group C: requires manual review (special obligations).
    * Group D/E: never auto-download.
    """
    if definition.group in ("D", "E"):
        return False
    if not provider_allows_download:
        return False
    if definition.group == "C":
        return False  # manual review queue
    return True
