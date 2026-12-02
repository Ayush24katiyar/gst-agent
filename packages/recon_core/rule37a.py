"""Deterministic Rule 37A tracker.

Rule 37A of the CGST Rules: if a supplier has reported an invoice or debit
note in GSTR-1/IFF but has not filed the corresponding GSTR-3B by 30 September
of the following financial year, the recipient must reverse the ITC claimed on
that document. The reversal is reported in GSTR-3B Table 4(B)(2), and the ITC
can be re-claimed when the supplier later files.

This module joins the purchase register (books rows, used as the claimed-ITC
basis) with a supplier GSTR-3B filing-status list and flags every document as:

- safe          supplier's 3B for that month is filed
- reversal_due  supplier's 3B for that month is not filed
- unknown       no status row on file; the CA must verify on the portal

Credit notes are excluded: Rule 37A applies to invoices and debit notes only.
The claimed-ITC basis is the tax total of the books row; a CA must confirm the
actual ITC claimed on each document before a pilot. Everything here is
deterministic code - no LLM decides a reversal.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from recon_core import reason_codes as rc
from recon_core.models import InvoiceRecord

ZERO = Decimal(0)

SAFE = "safe"
REVERSAL_DUE = "reversal_due"
UNKNOWN = "unknown"

_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


@dataclass(frozen=True)
class Supplier3bStatus:
    supplier_gstin: str
    supplier_name: str | None
    fp: str
    status: str  # filed | not_filed
    filed_date: date | None = None


@dataclass(frozen=True)
class Rule37aRow:
    invoice: InvoiceRecord
    state: str  # safe | reversal_due | unknown
    deadline: date | None
    reason_codes: tuple[str, ...]
    reason: str


@dataclass
class _SupplierAcc:
    gstin: str
    name: str | None
    state: str = SAFE
    total: Decimal = ZERO
    months: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class Rule37aPlan:
    rows: list[Rule37aRow]
    reversal_total: Decimal
    unknown_total: Decimal
    per_supplier: dict[str, dict[str, object]]
    deadlines: dict[str, str]  # FY label -> 30 Sep date
    note: str

    @property
    def summary(self) -> dict[str, object]:
        counts = {"safe": 0, "reversal_due": 0, "unknown": 0}
        for row in self.rows:
            counts[row.state] += 1
        return {
            "documents": len(self.rows),
            "states": counts,
            "reversal_total": float(self.reversal_total),
            "unknown_total": float(self.unknown_total),
            "suppliers_unfiled": sum(
                1 for s in self.per_supplier.values() if s["state"] == REVERSAL_DUE
            ),
            "deadlines": self.deadlines,
            "note": self.note,
        }


def deadline_for_fp(fp: str) -> date:
    """'112025' -> 30 Sep 2026: the 37A deadline for that return period."""
    month = int(fp[:2])
    year = int(fp[2:])
    fy_start = year if month >= 4 else year - 1
    return date(fy_start + 1, 9, 30)


def format_fp(fp: str) -> str:
    """'112025' -> 'Nov 2025'; anything unexpected is returned as-is."""
    if len(fp) == 6 and fp.isdigit():
        month = int(fp[:2])
        if 1 <= month <= 12:
            return f"{_MONTHS[month - 1]} {fp[2:]}"
    return fp


def is_valid_fp(fp: str) -> bool:
    return len(fp) == 6 and fp.isdigit() and 1 <= int(fp[:2]) <= 12


def supplier_message(
    gstin: str,
    name: str | None,
    fp: str,
    total: Decimal,
    deadline: date,
    firm: str | None = None,
) -> str:
    """A ready-to-send message for a supplier whose 3B is not filed."""
    supplier = name or "Supplier"
    body = (
        f"Dear {supplier} (GSTIN {gstin}),\n"
        f"Your GSTR-3B for {format_fp(fp)} is not filed. Under Rule 37A we "
        f"are required to reverse ITC of ₹{total} on your documents by "
        f"{deadline.strftime('%d/%m/%Y')} if it remains unfiled. Kindly file "
        f"at the earliest and share the acknowledgment."
    )
    return f"{body}\n— {firm}" if firm else body


def build_rule37a_plan(
    books_records: list[InvoiceRecord],
    statuses: list[Supplier3bStatus],
    firm: str | None = None,
) -> Rule37aPlan:
    """Join books documents with supplier 3B statuses and flag each one."""
    # Latest status row per (supplier gstin, fp); later uploads override.
    status_by_key: dict[tuple[str, str], Supplier3bStatus] = {}
    for status in statuses:
        status_by_key[(status.supplier_gstin, status.fp)] = status

    rows: list[Rule37aRow] = []
    suppliers: dict[str, _SupplierAcc] = {}
    deadlines: dict[str, str] = {}

    for record in books_records:
        if record.document_type == "credit note":
            continue  # 37A covers invoices and debit notes only
        fp = record.period
        deadline = deadline_for_fp(fp) if is_valid_fp(fp) else None
        if deadline is not None:
            fy_label = f"FY {deadline.year - 1}-{str(deadline.year)[2:]}"
            deadlines[fy_label] = deadline.strftime("%d/%m/%Y")

        status_row = status_by_key.get((record.supplier_gstin, fp))
        if status_row is None:
            state, codes = UNKNOWN, (rc.RULE37A_UNKNOWN,)
        elif status_row.status == "filed":
            state, codes = SAFE, (rc.RULE37A_SAFE,)
        else:
            state, codes = REVERSAL_DUE, (rc.RULE37A_REVERSAL_DUE,)

        rows.append(Rule37aRow(
            invoice=record, state=state, deadline=deadline,
            reason_codes=codes,
            reason="; ".join(rc.REASONS[code] for code in codes),
        ))

        supplier = suppliers.setdefault(
            record.supplier_gstin or "unknown",
            _SupplierAcc(gstin=record.supplier_gstin or "unknown",
                         name=record.supplier_name),
        )
        supplier.total += record.tax_total
        if is_valid_fp(fp):
            supplier.months.add(fp)
        if state == REVERSAL_DUE:
            supplier.state = REVERSAL_DUE
        elif state == UNKNOWN and supplier.state != REVERSAL_DUE:
            supplier.state = UNKNOWN

    reversal_total = sum((r.invoice.tax_total for r in rows if r.state == REVERSAL_DUE), ZERO)
    unknown_total = sum((r.invoice.tax_total for r in rows if r.state == UNKNOWN), ZERO)

    per_supplier: dict[str, dict[str, object]] = {}
    for supplier in suppliers.values():
        months = sorted(supplier.months, key=lambda fp: (fp[2:], fp[:2]))
        message = ""
        if supplier.state == REVERSAL_DUE and months:
            message = supplier_message(
                supplier.gstin, supplier.name, months[-1], supplier.total,
                deadline_for_fp(months[-1]), firm,
            )
        per_supplier[supplier.gstin] = {
            "gstin": supplier.gstin,
            "name": supplier.name,
            "state": supplier.state,
            "total": float(supplier.total),
            "months": months,
            "message": message,
        }

    note = (
        "Rule 37A: reverse ITC where the supplier filed GSTR-1/IFF but not "
        "GSTR-3B by 30 September of the following financial year. The "
        "claimed-ITC basis is the tax total of the books row; a CA must "
        "confirm the amounts before a pilot."
    )
    return Rule37aPlan(
        rows=rows, reversal_total=reversal_total, unknown_total=unknown_total,
        per_supplier=per_supplier, deadlines=deadlines, note=note,
    )
