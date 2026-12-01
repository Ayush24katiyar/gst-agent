"""Score matcher output against a ground-truth answer key (plan s8.5, s2)."""

from __future__ import annotations

from recon_core.matcher import MatchResult
from recon_core.models import InvoiceRecord
from recon_core.normalise import normalise_invoice_number


def score_results(
    result: MatchResult,
    two_b: list[InvoiceRecord],
    books: list[InvoiceRecord],
    truth: dict,
) -> dict:
    two_b_by_row = {r.source_row: r for r in two_b}
    books_by_row = {r.source_row: r for r in books}
    truth_by_number = {
        c["document_number_2b"]: c for c in truth["cases"] if c.get("document_number_2b")
    }
    expected_matches = [
        c for c in truth["cases"]
        if c["bucket"] in {"matched", "matched_with_differences"}
    ]

    correct_auto = 0
    total_auto = 0
    correct_cases: set[str] = set()
    mistakes: list[dict] = []

    for decision in result.decisions:
        doc = two_b_by_row.get(decision.two_b_row)
        case = truth_by_number.get(doc.invoice_number) if doc else None
        if case is None:
            if decision.confidence != "low":
                total_auto += 1
                mistakes.append({"case_id": None, "reason_codes": decision.reason_codes})
            continue

        expected_numbers = {normalise_invoice_number(case["document_number_pr"])}
        actual_numbers = {
            normalise_invoice_number(books_by_row[row].invoice_number)
            for row in decision.books_rows if row in books_by_row
        }
        ok = case["bucket"] == decision.bucket and actual_numbers == expected_numbers

        if decision.confidence != "low":
            total_auto += 1
            if ok:
                correct_auto += 1
            else:
                mistakes.append({
                    "case_id": case["case_id"],
                    "expected_bucket": case["bucket"],
                    "actual_bucket": decision.bucket,
                    "reason_codes": decision.reason_codes,
                })
        if ok:
            correct_cases.add(case["case_id"])

    precision = correct_auto / total_auto if total_auto else 0.0
    recall = len(correct_cases) / len(expected_matches) if expected_matches else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "review_queue_size": len(result.review_queue),
        "auto_matches": total_auto,
        "expected_matches": len(expected_matches),
        "mistakes": mistakes,
    }
