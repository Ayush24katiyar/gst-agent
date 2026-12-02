"""Phase 2 tests: deterministic, explainable matching against known ground truth."""

from __future__ import annotations

import json
import random
from pathlib import Path

from recon_core.config import MatcherConfig
from recon_core.matcher import match
from recon_core.normalise import normalise_invoice_number
from recon_core.parsers import parse_gstr2b, parse_purchase_register
from recon_core.scoring import score_results

SYNTHETIC = Path(__file__).parent
GOLDEN = Path(__file__).parents[1] / "golden" / "gstr2b_sample.json"
GOLDEN_BOOKS = Path(__file__).parents[1] / "golden" / "gstr2b_purchase_register.csv"


def fixture():
    two_b = parse_gstr2b(SYNTHETIC / "sample_2b.json")
    books = parse_purchase_register(SYNTHETIC / "sample_purchase_register.csv")
    truth = json.loads((SYNTHETIC / "ground_truth.json").read_text(encoding="utf-8"))
    return two_b, books, truth


def test_normalisation_table():
    assert len({normalise_invoice_number(x) for x in ("INV/001", "inv-1", "0001")}) == 1
    assert normalise_invoice_number("INV/001/24-25") == "1"
    assert normalise_invoice_number("INV/2025/01") == "202501"


def test_all_synthetic_cases_are_classified():
    two_b, books, _ = fixture()
    result = match(two_b, books)
    assert len(result.decisions) == 15
    assert len(result.books_only) == 1
    assert len(result.two_b_only) == 1
    assert all(d.bucket in {"matched", "matched_with_differences"} for d in result.decisions)


def test_precision_and_review_queue_are_within_bar():
    two_b, books, truth = fixture()
    scores = score_results(match(two_b, books), two_b, books, truth)
    assert scores["precision"] == 1.0
    assert scores["recall"] == 1.0
    assert scores["review_queue_size"] <= 3
    assert scores["mistakes"] == []


def test_every_decision_is_explainable():
    two_b, books, _ = fixture()
    for decision in match(two_b, books).decisions:
        assert decision.reason
        assert decision.reason_codes
        assert decision.confidence in {"high", "medium", "low"}
        assert 0.0 <= decision.score <= 1.0
        assert 1 <= decision.tier <= 4


def test_one_invoice_is_never_matched_twice():
    two_b, books, _ = fixture()
    result = match(two_b, books)
    left = [d.two_b_row for d in result.decisions]
    right = [row for d in result.decisions for row in d.books_rows]
    assert len(left) == len(set(left))
    assert len(right) == len(set(right))


def test_results_do_not_depend_on_row_order():
    two_b, books, _ = fixture()
    expected = {(d.two_b_row, d.books_rows, d.bucket, d.reason_codes) for d in match(two_b, books).decisions}
    rng = random.Random(7)
    for _ in range(5):
        shuffled_b, shuffled_p = list(two_b), list(books)
        rng.shuffle(shuffled_b)
        rng.shuffle(shuffled_p)
        actual = {(d.two_b_row, d.books_rows, d.bucket, d.reason_codes) for d in match(shuffled_b, shuffled_p).decisions}
        assert actual == expected


def test_known_difference_reason_codes():
    two_b, books, _ = fixture()
    codes = {code for d in match(two_b, books).decisions for code in d.reason_codes}
    for expected in ("DOCNO_TYPO", "DATE_SHIFT", "VALUE_DIFF", "TAX_HEAD_SWAP", "DUPLICATE_IN_PR"):
        assert expected in codes, expected


def test_grouped_match_keeps_one_2b_invoice():
    two_b, books, _ = fixture()
    grouped = [d for d in match(two_b, books).decisions if len(d.books_rows) > 1]
    assert len(grouped) == 1
    assert grouped[0].tier == 4


def test_thresholds_live_in_config():
    two_b, books, _ = fixture()
    strict = match(two_b, books, MatcherConfig(date_tolerance_days=0))
    loose = match(two_b, books, MatcherConfig(date_tolerance_days=5))
    def date_shift_bucket(result):
        for d in result.decisions:
            if "DATE_SHIFT" in d.reason_codes:
                return d.bucket, d.confidence
        return None
    assert date_shift_bucket(strict) != date_shift_bucket(loose)


def test_golden_file_also_matches_itself():
    two_b = parse_gstr2b(GOLDEN)
    books = parse_purchase_register(GOLDEN_BOOKS)
    result = match(two_b, books)
    # The public sample and its companion register are not a designed answer key.
    assert len(result.decisions) >= 8
    assert len(result.review_queue) <= 3
