"""Pre-filing credit check.

Compares the credit a filer plans to claim against the ITC that GSTR-2B
supports. UNVERIFIED against a CA; see docs/domain-notes.md.

Pure functions only: records in, numbers out.
"""

from __future__ import annotations

from decimal import Decimal

from recon_core.models import InvoiceRecord

__all__ = ["check_claim", "safe_amount"]


def safe_amount(two_b_records: list[InvoiceRecord]) -> Decimal:
    """ITC supported by 2B: every 2B row whose itc_available is not 'N'."""
    return sum(
        (record.igst + record.cgst + record.sgst + record.cess
         for record in two_b_records if record.itc_available != "N"),
        Decimal(0),
    )


def check_claim(two_b_records: list[InvoiceRecord], planned_credit: Decimal) -> dict:
    safe = safe_amount(two_b_records)
    warning = (
        "Planned credit exceeds the amount supported by GSTR-2B"
        if planned_credit > safe
        else ""
    )
    return {
        "planned_credit": float(planned_credit),
        "safe_amount": float(safe),
        "warning": warning,
    }
