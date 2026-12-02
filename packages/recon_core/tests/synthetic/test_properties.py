"""Property tests for the matcher (plan s2: row-order independence, no double match)."""

from __future__ import annotations

import json
import random
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st
from recon_core.matcher import match
from recon_core.parsers import parse_gstr2b, parse_purchase_register

SYNTHETIC = Path(__file__).parent


def _fixtures():
    return (
        parse_gstr2b(SYNTHETIC / "sample_2b.json"),
        parse_purchase_register(SYNTHETIC / "sample_purchase_register.csv"),
    )


def _signature(result):
    return tuple(sorted(
        (d.two_b_row, d.books_rows, d.bucket, d.tier, d.reason_codes) for d in result.decisions
    ))


@given(st.integers(min_value=0, max_value=10000))
@settings(deadline=None)
def test_row_order_does_not_change_the_result(seed: int):
    two_b, books = _fixtures()
    rng = random.Random(seed)
    rng.shuffle(two_b)
    rng.shuffle(books)
    assert _signature(match(two_b, books)) == _signature(match(*_fixtures()))


@given(st.integers(min_value=0, max_value=10000))
@settings(deadline=None)
def test_no_invoice_is_used_twice(seed: int):
    two_b, books = _fixtures()
    rng = random.Random(seed)
    rng.shuffle(two_b)
    rng.shuffle(books)
    result = match(two_b, books)
    left = [d.two_b_row for d in result.decisions]
    right = [r for d in result.decisions for r in d.books_rows]
    assert len(left) == len(set(left))
    assert len(right) == len(set(right))
    assert not (set(left) & set(result.two_b_only))
    assert not (set(right) & set(result.books_only))


def test_ground_truth_is_well_formed():
    truth = json.loads((SYNTHETIC / "ground_truth.json").read_text(encoding="utf-8"))
    assert len({c["case_id"] for c in truth["cases"]}) == len(truth["cases"])
