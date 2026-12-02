"""Deterministic matching: two record lists in, decisions + mismatch items out."""

from __future__ import annotations

from fastapi import APIRouter
from recon_core.matcher import match

from apps.api.schemas.contracts import MatchRequest, decision_json

router = APIRouter(prefix="/api", tags=["match"])


@router.post("/match")
def run_match(body: MatchRequest):
    result = match(body.two_b, body.books)
    decisions = [decision_json(d) for d in result.decisions]

    # One queue item per unresolved pairing. The browser assigns ids; rows are
    # referenced by their source_row so it can point at its own stored records.
    items: list[dict] = [
        {"bucket": d.bucket, "two_b_row": d.two_b_row, "books_rows": list(d.books_rows)}
        for d in result.decisions
        if d.bucket != "matched"
    ]
    items += [
        {"bucket": "books_only", "two_b_row": None, "books_rows": [row]}
        for row in result.books_only
    ]
    items += [
        {"bucket": "2b_only", "two_b_row": row, "books_rows": []}
        for row in result.two_b_only
    ]

    return {
        "decisions": decisions,
        "items": items,
        "counts": {
            "decisions": len(decisions),
            "review_queue": len(result.review_queue),
            "items": len(items),
        },
    }
