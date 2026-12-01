"""Deterministic four-tier matcher (implementation plan s8.4).

No LLM, no row-order dependence, no invoice matched twice, every decision explains
itself. Thresholds come from MatcherConfig.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from difflib import SequenceMatcher
from itertools import combinations

from recon_core import reason_codes as rc
from recon_core.config import MatcherConfig
from recon_core.models import InvoiceRecord

ZERO = Decimal(0)


@dataclass(frozen=True)
class Decision:
    two_b_row: int
    books_rows: tuple[int, ...]
    bucket: str
    tier: int
    score: float
    reason_codes: tuple[str, ...]
    reason: str
    confidence: str


@dataclass
class MatchResult:
    decisions: list[Decision]
    books_only: list[int]
    two_b_only: list[int]

    @property
    def review_queue(self) -> list[Decision]:
        return [d for d in self.decisions if d.confidence == "low"]


def _document_codes(doc: InvoiceRecord) -> list[str]:
    codes: list[str] = []
    if doc.table in {"b2ba", "cdnra"}:
        codes.append(rc.AMENDMENT)
    if doc.document_type == "credit note":
        codes.append(rc.CREDIT_NOTE)
    elif doc.document_type == "debit note":
        codes.append(rc.DEBIT_NOTE)
    return codes


def _tax_tuple(record: InvoiceRecord) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    return (record.igst, record.cgst, record.sgst, record.cess)


def _same_document(a: InvoiceRecord, b: InvoiceRecord) -> bool:
    return (
        a.invoice_number_normalised == b.invoice_number_normalised
        and a.invoice_number.strip().upper() == b.invoice_number.strip().upper()
        and a.invoice_date == b.invoice_date
        and a.taxable_value == b.taxable_value
        and _tax_tuple(a) == _tax_tuple(b)
    )


def _score_and_codes(
    two_b: InvoiceRecord, book: InvoiceRecord, cfg: MatcherConfig
) -> tuple[float, list[str]]:
    codes: list[str] = []
    score = 1.0

    if two_b.invoice_number_normalised != book.invoice_number_normalised:
        ratio = SequenceMatcher(None, two_b.invoice_number_normalised, book.invoice_number_normalised).ratio()
        if ratio < cfg.fuzzy_number_ratio:
            return 0.0, []
        codes.append(rc.FUZZY_NUMBER)
        score -= 0.20
    elif two_b.invoice_number.strip().upper() != book.invoice_number.strip().upper():
        codes.append(rc.DOCNO_TYPO)
        score -= 0.05

    gap = abs((two_b.invoice_date - book.invoice_date).days)
    if gap:
        if gap > cfg.date_tolerance_days:
            return 0.0, []
        codes.append(rc.DATE_SHIFT)
        score -= min(0.20, 0.05 * gap)

    if abs(two_b.taxable_value - book.taxable_value) > cfg.value_tolerance:
        codes.append(rc.VALUE_DIFF)
        score -= 0.25

    a_tax, b_tax = _tax_tuple(two_b), _tax_tuple(book)
    if a_tax != b_tax:
        a_total, b_total = sum(a_tax, ZERO), sum(b_tax, ZERO)
        if abs(a_total - b_total) <= cfg.tax_head_tolerance:
            codes.append(rc.TAX_HEAD_SWAP)
            score -= 0.15
        else:
            codes.append(rc.TAX_AMOUNT_DIFF)
            score -= 0.25

    return max(0.0, round(score, 4)), codes


def _group_candidates(
    two_b: InvoiceRecord, pool: list[InvoiceRecord], cfg: MatcherConfig
) -> list[InvoiceRecord]:
    """Several books rows whose totals equal one 2B document (tier 4)."""
    for size in range(2, min(cfg.max_group_size, len(pool)) + 1):
        for group in combinations(pool, size):
            taxable = sum((r.taxable_value for r in group), ZERO)
            taxes = [sum((r.igst for r in group), ZERO), sum((r.cgst for r in group), ZERO),
                     sum((r.sgst for r in group), ZERO), sum((r.cess for r in group), ZERO)]
            if abs(taxable - two_b.taxable_value) <= cfg.value_tolerance and taxes == list(_tax_tuple(two_b)):
                return list(group)
    return []


def _confidence(score: float, cfg: MatcherConfig) -> str:
    if score >= cfg.high_confidence_at:
        return "high"
    if score >= cfg.auto_confidence_at:
        return "medium"
    return "low"


def match(
    two_b_records: list[InvoiceRecord],
    books_records: list[InvoiceRecord],
    config: MatcherConfig | None = None,
) -> MatchResult:
    cfg = config or MatcherConfig()
    # Stable order makes the winner deterministic regardless of input row order.
    two_b_sorted = sorted(two_b_records, key=lambda r: (r.invoice_number_normalised, r.source_row))
    books_sorted = sorted(books_records, key=lambda r: (r.invoice_number_normalised, r.source_row))

    by_gstin: dict[str, list[InvoiceRecord]] = defaultdict(list)
    for record in books_sorted:
        by_gstin[record.supplier_gstin].append(record)

    used_books: set[int] = set()
    used_two_b: set[int] = set()
    decisions: list[Decision] = []

    for doc in two_b_sorted:
        pool = [
            b for b in (books_sorted if not doc.supplier_gstin else by_gstin.get(doc.supplier_gstin, []))
            if b.source_row not in used_books
        ]
        if not pool:
            continue

        best: tuple[InvoiceRecord, float, list[str], int] | None = None
        for book in pool:
            if _same_document(doc, book):
                best = (book, 1.0, [rc.EXACT], 1)
                break
        if best is None:
            for book in pool:
                if doc.invoice_number_normalised == book.invoice_number_normalised:
                    score, codes = _score_and_codes(doc, book, cfg)
                    if score >= cfg.min_score:
                        best = (book, score, codes, 2)
                        break
        if best is None:
            for book in pool:
                score, codes = _score_and_codes(doc, book, cfg)
                if rc.FUZZY_NUMBER in codes and score >= cfg.min_score:
                    best = (book, score, codes, 3)
                    break

        group: list[InvoiceRecord]
        if best is not None:
            book, score, codes, tier = best
            group = [book]
            duplicates = [b for b in pool if b.source_row != book.source_row and _same_document(b, book)]
            if duplicates:
                group.extend(duplicates[:cfg.max_group_size - 1])
                tier = 4
                codes = codes + [rc.DUPLICATE_IN_PR]
        else:
            group = _group_candidates(doc, pool, cfg)
            if group:
                tier, score, codes = 4, 0.90, [rc.GROUPED_TOTAL]

        if not group:
            continue

        codes = list(dict.fromkeys(codes + _document_codes(doc)))
        confidence = _confidence(score, cfg)
        if confidence == "low":
            codes.append(rc.REVIEW_LOW_CONFIDENCE)
        bucket = "matched" if not set(codes) & rc.DIFFERENCE_CODES else "matched_with_differences"
        reason = f"Tier {tier}: " + "; ".join(rc.REASONS[code] for code in codes)

        decision = Decision(
            two_b_row=doc.source_row,
            books_rows=tuple(r.source_row for r in group),
            bucket=bucket, tier=tier, score=score,
            reason_codes=tuple(codes), reason=reason, confidence=confidence,
        )
        decisions.append(decision)
        used_two_b.add(doc.source_row)
        used_books.update(r.source_row for r in group)

    return MatchResult(
        decisions=decisions,
        books_only=sorted({r.source_row for r in books_sorted} - used_books),
        two_b_only=sorted({r.source_row for r in two_b_sorted} - used_two_b),
    )
