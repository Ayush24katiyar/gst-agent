"""Deterministic IMS action suggester (pre-2B workflow).

GSTR-2B is generated on the 14th and only accepted IMS records become eligible
ITC, so the CA must decide Accept / Reject / Pending before that date. This
module runs the standard matcher with the IMS download on the portal side and
the purchase register on the books side, then derives one suggested portal
action per IMS record from the match outcome.

Rules (no LLM, every suggestion explains itself):

- No portal action yet + clean match                      -> ACCEPT
- No portal action yet + itc not eligible                 -> REJECT
- No portal action yet + differences / low confidence     -> PENDING
- No portal action yet + in IMS but not in books          -> PENDING
- Already accepted on the portal                          -> keep (review if amounts differ)
- Already rejected / pending on the portal                -> keep
- In books but absent from IMS                            -> follow-up (supplier has not filed)

The follow-up list drives vendor communication: the supplier must file
GSTR-1/IFF before the record can be accepted.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from recon_core import reason_codes as rc
from recon_core.config import MatcherConfig
from recon_core.matcher import Decision, MatchResult, match
from recon_core.models import InvoiceRecord

ZERO = Decimal(0)

ACCEPT = "ACCEPT"
REJECT = "REJECT"
PENDING = "PENDING"

_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _format_period(period: str) -> str:
    """'112025' -> 'Nov 2025'; anything unexpected is returned as-is."""
    if len(period) == 6 and period.isdigit():
        month = int(period[:2])
        if 1 <= month <= 12:
            return f"{_MONTHS[month - 1]} {period[2:]}"
    return period or "this month"

# Portal actions that block a change of decision; changing an accepted record
# after 2B generation is restricted, so never auto-reverse one.
KEEP_CODES = {"A": rc.KEEP_ACCEPTED, "R": rc.KEEP_REJECTED, "P": rc.KEEP_PENDING}


@dataclass(frozen=True)
class ImsAction:
    ims_row: int
    action: str  # ACCEPT | REJECT | PENDING
    existing_action: str | None
    changed: bool
    needs_review: bool
    confidence: str
    reason_codes: tuple[str, ...]
    reason: str
    books_rows: tuple[int, ...]


@dataclass(frozen=True)
class FollowUp:
    books_row: int
    reason_codes: tuple[str, ...]
    reason: str
    message: str


@dataclass(frozen=True)
class ImsActionPlan:
    actions: list[ImsAction]
    follow_ups: list[FollowUp]
    safe_itc: Decimal
    pending_itc: Decimal
    rejected_itc: Decimal
    action_window_note: str

    @property
    def summary(self) -> dict[str, object]:
        counts: dict[str, int] = {"accept": 0, "reject": 0, "pending": 0, "needs_review": 0}
        for a in self.actions:
            counts[a.action.lower()] += 1
            if a.needs_review:
                counts["needs_review"] += 1
        return {
            "actions": counts,
            "follow_ups": len(self.follow_ups),
            "safe_itc": float(self.safe_itc),
            "pending_itc": float(self.pending_itc),
            "rejected_itc": float(self.rejected_itc),
            "action_window_note": self.action_window_note,
        }


def follow_up_message(record: InvoiceRecord, firm: str | None = None) -> str:
    """Short vendor message a CA can send as-is over WhatsApp or email."""
    supplier = record.supplier_name or "Supplier"
    gstin = f" (GSTIN {record.supplier_gstin})" if record.supplier_gstin else ""
    body = (
        f"Dear {supplier}{gstin},\n"
        f"Your document {record.invoice_number} dated "
        f"{record.invoice_date.strftime('%d/%m/%Y')} for "
        f"₹{record.grand_total} (tax ₹{record.tax_total}) is not showing in our "
        f"IMS/GSTR-2B for {_format_period(record.period)}. Kindly check your "
        f"GSTR-1/IFF filing and share the acknowledgment."
    )
    return f"{body}\n— {firm}" if firm else body


def _suggest_for_decision(
    decision: Decision,
    ims_record: InvoiceRecord,
) -> ImsAction:
    existing = ims_record.ims_action
    codes = list(decision.reason_codes)

    if existing is not None:
        keep_code = KEEP_CODES[existing]
        action = {"A": ACCEPT, "R": REJECT, "P": PENDING}[existing]
        reason_codes = tuple(dict.fromkeys(codes + [keep_code]))
        needs_review = existing == "A" and (
            bool(set(codes) & rc.DIFFERENCE_CODES) or decision.confidence == "low"
        )
        reason = "; ".join(rc.REASONS[code] for code in reason_codes)
        return ImsAction(
            ims_row=decision.two_b_row, action=action, existing_action=existing,
            changed=False, needs_review=needs_review, confidence=decision.confidence,
            reason_codes=reason_codes, reason=reason, books_rows=decision.books_rows,
        )

    if ims_record.itc_available == "N":
        return ImsAction(
            ims_row=decision.two_b_row, action=REJECT, existing_action=None,
            changed=True, needs_review=False, confidence="high",
            reason_codes=(rc.NO_ITC_ELIGIBLE,), reason=rc.REASONS[rc.NO_ITC_ELIGIBLE],
            books_rows=decision.books_rows,
        )

    if decision.bucket == "matched" and decision.confidence == "high":
        codes = list(dict.fromkeys(codes + [rc.SUGGEST_ACCEPT]))
        return ImsAction(
            ims_row=decision.two_b_row, action=ACCEPT, existing_action=None,
            changed=True, needs_review=False, confidence=decision.confidence,
            reason_codes=tuple(codes), reason="; ".join(rc.REASONS[code] for code in codes),
            books_rows=decision.books_rows,
        )

    codes = list(dict.fromkeys(codes + [rc.SUGGEST_PENDING]))
    return ImsAction(
        ims_row=decision.two_b_row, action=PENDING, existing_action=None,
        changed=True, needs_review=decision.confidence == "low",
        confidence=decision.confidence,
        reason_codes=tuple(codes), reason="; ".join(rc.REASONS[code] for code in codes),
        books_rows=decision.books_rows,
    )


def suggest_ims_actions(
    ims_records: list[InvoiceRecord],
    books_records: list[InvoiceRecord],
    config: MatcherConfig | None = None,
    firm: str | None = None,
) -> ImsActionPlan:
    """Match books against IMS and suggest one portal action per IMS record."""
    cfg = config or MatcherConfig()
    result: MatchResult = match(ims_records, books_records, cfg)

    ims_by_row = {r.source_row: r for r in ims_records}
    books_by_row = {r.source_row: r for r in books_records}

    actions: list[ImsAction] = []
    for decision in result.decisions:
        ims_record = ims_by_row.get(decision.two_b_row)
        if ims_record is None:
            continue
        actions.append(_suggest_for_decision(decision, ims_record))

    # IMS records the matcher could not pair with any books row.
    for row in result.two_b_only:
        record = ims_by_row[row]
        ims_codes = [rc.NOT_IN_BOOKS]
        if record.ims_action is None:
            ims_codes.append(rc.SUGGEST_PENDING)
            needs_review = True
        else:
            ims_codes.append(KEEP_CODES[record.ims_action])
            needs_review = False
        ims_action = {None: PENDING, "A": ACCEPT, "R": REJECT, "P": PENDING}[record.ims_action]
        actions.append(ImsAction(
            ims_row=row, action=ims_action, existing_action=record.ims_action,
            changed=record.ims_action is None, needs_review=needs_review,
            confidence="low",
            reason_codes=tuple(dict.fromkeys(ims_codes)),
            reason="; ".join(rc.REASONS[code] for code in ims_codes),
            books_rows=(),
        ))

    actions.sort(key=lambda a: a.ims_row)

    # Books rows with no IMS record: the supplier has not filed (or filed late).
    follow_ups: list[FollowUp] = []
    for row in result.books_only:
        record = books_by_row[row]
        codes = (rc.SUPPLIER_NOT_FILED,)
        follow_ups.append(FollowUp(
            books_row=row, reason_codes=codes, reason=rc.REASONS[rc.SUPPLIER_NOT_FILED],
            message=follow_up_message(record, firm),
        ))
    follow_ups.sort(key=lambda f: f.books_row)

    safe = pending = rejected = ZERO
    for item in actions:
        record = ims_by_row[item.ims_row]
        if item.action == ACCEPT:
            safe += record.tax_total
        elif item.action == PENDING:
            pending += record.tax_total
        else:
            rejected += record.tax_total

    note = (
        "Act in IMS before the 14th of the month; only accepted records become "
        "eligible ITC in the GSTR-2B generated on the 14th. Accepted records can "
        "no longer be changed after 2B generation."
    )
    return ImsActionPlan(
        actions=actions, follow_ups=follow_ups, safe_itc=safe,
        pending_itc=pending, rejected_itc=rejected, action_window_note=note,
    )
