"""Pre-filing check arithmetic. UNVERIFIED against a CA; see docs/domain-notes.md."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID
from apps.api.models import Claim, Invoice, new_id


def safe_amount(db: Session, period_id: str) -> Decimal:
    invoices = db.scalars(select(Invoice).where(
        Invoice.firm_id == LOCAL_FIRM_ID, Invoice.period_id == period_id,
        Invoice.source == "2B")).all()
    return sum(
        (Decimal(str(i.igst)) + Decimal(str(i.cgst)) + Decimal(str(i.sgst)) + Decimal(str(i.cess))
         for i in invoices if i.itc_available != "N"),
        Decimal(0),
    )


def check_claim(db: Session, period_id: str, planned_credit: Decimal, *, created_by: str) -> dict:
    safe = safe_amount(db, period_id)
    warning = "Planned credit exceeds the amount supported by GSTR-2B" if planned_credit > safe else ""
    db.add(Claim(id=new_id(), firm_id=LOCAL_FIRM_ID, period_id=period_id,
                 planned_credit=float(planned_credit), safe_amount=float(safe),
                 warning=warning, created_by=created_by))
    db.commit()
    return {"planned_credit": float(planned_credit), "safe_amount": float(safe), "warning": warning}
