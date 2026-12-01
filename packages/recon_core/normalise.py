"""Deterministic normalisation helpers. Thresholds and rules stay in config."""

from __future__ import annotations

import re

_PUNCT = re.compile(r"[\s\-_./\\]+")
_LEADING_ZEROS = re.compile(r"^0+(?=\d)")


def normalise_invoice_number(raw: str) -> str:
    """INV/001, inv-1 and 0001 all collapse to the same key, as required in s2."""
    text = (raw or "").strip().upper()
    # Drop a trailing FY suffix such as /24-25 before removing punctuation.
    text = re.sub(r"[-/\s](20)?\d{2}-\d{2}$", "", text)
    cleaned = _PUNCT.sub("", text)
    # Drop the alphabetic series prefix (INV, B, EST ...), then leading zeros.
    core = re.sub(r"^[A-Z]+", "", cleaned)
    return _LEADING_ZEROS.sub("", core)


def normalise_gstin(raw: str) -> str:
    return (raw or "").strip().upper()
