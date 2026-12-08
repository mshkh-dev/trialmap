"""Eligibility criteria parser for ClinicalTrials.gov free-text criteria."""

from __future__ import annotations

import re
from typing import Any

# Match headers at the start of a line (with optional markdown #, *, -, whitespace)
_INCL_RE = re.compile(
    r"^\s*(?:[#*\->]+\s*)?(?:key\s+)?(?:inclusion|eligibility)(?:\s+criteria)?\s*[:*\-]+\s*$",
    re.IGNORECASE | re.MULTILINE,
)
_EXCL_RE = re.compile(
    r"^\s*(?:[#*\->]+\s*)?(?:key\s+)?exclusion(?:\s+criteria)?\s*[:*\-]+\s*$",
    re.IGNORECASE | re.MULTILINE,
)
_BULLET_RE = re.compile(r"^\s*(?:[-*•]+|\d+[.)]|\([a-zA-Z0-9]+\))\s+", re.MULTILINE)


def _clean_text(text: str) -> str:
    """Clean bullets, numbering, and excessive blank lines."""
    cleaned = _BULLET_RE.sub("", text)
    lines = [line.strip() for line in cleaned.splitlines()]
    non_empty = [line for line in lines if line]
    return "\n".join(non_empty).strip()


def parse_eligibility(raw_criteria: str | None) -> dict[str, Any]:
    """Split eligibilityCriteria into inclusion_text and exclusion_text.

    Returns dict with:
      inclusion_text, exclusion_text, raw_text, criteria_parsed, parse_case
    """
    if not raw_criteria or not raw_criteria.strip():
        return {
            "inclusion_text": "",
            "exclusion_text": "",
            "raw_text": "",
            "criteria_parsed": False,
            "parse_case": "none",
        }

    # Normalize line endings
    text = raw_criteria.replace("\r\n", "\n").replace("\r", "\n").strip()

    incl_match = _INCL_RE.search(text)
    excl_match = _EXCL_RE.search(text)

    if incl_match and excl_match:
        if incl_match.start() < excl_match.start():
            incl_raw = text[incl_match.end() : excl_match.start()]
            excl_raw = text[excl_match.end() :]
        else:
            excl_raw = text[excl_match.end() : incl_match.start()]
            incl_raw = text[incl_match.end() :]
        return {
            "inclusion_text": _clean_text(incl_raw),
            "exclusion_text": _clean_text(excl_raw),
            "raw_text": text,
            "criteria_parsed": True,
            "parse_case": "both",
        }

    if incl_match:
        incl_raw = text[incl_match.end() :]
        return {
            "inclusion_text": _clean_text(incl_raw),
            "exclusion_text": "",
            "raw_text": text,
            "criteria_parsed": True,
            "parse_case": "incl_only",
        }

    if excl_match:
        excl_raw = text[excl_match.end() :]
        return {
            "inclusion_text": "",
            "exclusion_text": _clean_text(excl_raw),
            "raw_text": text,
            "criteria_parsed": False,
            "parse_case": "excl_only",
        }

    return {
        "inclusion_text": "",
        "exclusion_text": "",
        "raw_text": text,
        "criteria_parsed": False,
        "parse_case": "none",
    }
