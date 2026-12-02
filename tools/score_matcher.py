"""Score the matcher against an answer key and act as a CI regression gate.

    python tools/score_matcher.py \
        --two-b tests/synthetic/sample_2b.json \
        --books tests/synthetic/sample_purchase_register.csv \
        --truth tests/synthetic/ground_truth.json

Exit code 1 when precision drops below the bar or the review queue grows past the
limit. Thresholds are agreed with CA partners before being enforced.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from recon_core.matcher import match
from recon_core.parsers import parse_gstr2b, parse_purchase_register
from recon_core.scoring import score_results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--two-b", type=Path, required=True)
    parser.add_argument("--books", type=Path, required=True)
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--min-precision", type=float, default=1.0)
    parser.add_argument("--max-review", type=int, default=3)
    args = parser.parse_args()

    two_b = parse_gstr2b(args.two_b)
    books = parse_purchase_register(args.books)
    truth = json.loads(args.truth.read_text(encoding="utf-8"))
    scores = score_results(match(two_b, books), two_b, books, truth)

    print(f"documents: 2B={len(two_b)} books={len(books)}")
    print(f"precision: {scores['precision']:.4f} (bar {args.min_precision:.4f})")
    print(f"recall:    {scores['recall']:.4f}")
    print(f"review queue: {scores['review_queue_size']} (max {args.max_review})")
    print(f"mistakes:  {scores['mistakes']}")

    failed = scores["precision"] < args.min_precision or scores["review_queue_size"] > args.max_review
    if failed:
        raise SystemExit("REGRESSION GATE FAILED")


if __name__ == "__main__":
    main()
