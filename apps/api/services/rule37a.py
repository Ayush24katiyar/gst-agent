"""Rule 37A tracker: match books documents against supplier GSTR-3B status."""

from __future__ import annotations

from datetime import date

from recon_core.rule37a import Supplier3bStatus as Core3bStatus
from recon_core.rule37a import build_rule37a_plan
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID
from apps.api.models import Gstin, Invoice, Period, Supplier3bStatus
from apps.api.services.matching import to_record


def rule37a_plan(db: Session, gstin: Gstin):
    periods = db.scalars(select(Period).where(
        Period.firm_id == LOCAL_FIRM_ID, Period.gstin_id == gstin.id)).all()
    fp_by_period = {p.id: p.fp for p in periods}
    invoices = (
        db.scalars(select(Invoice).where(
            Invoice.firm_id == LOCAL_FIRM_ID, Invoice.source == "books",
            Invoice.period_id.in_(fp_by_period.keys()))).all()
        if periods else []
    )
    records = []
    for i in invoices:
        record = to_record(i)
        record.period = fp_by_period[i.period_id]
        records.append(record)

    status_rows = db.scalars(select(Supplier3bStatus).where(
        Supplier3bStatus.firm_id == LOCAL_FIRM_ID,
        Supplier3bStatus.gstin_id == gstin.id,
    ).order_by(Supplier3bStatus.created_at)).all()
    statuses = [
        Core3bStatus(
            supplier_gstin=s.supplier_gstin, supplier_name=s.supplier_name,
            fp=s.fp, status=s.status,
            filed_date=date.fromisoformat(s.filed_date) if s.filed_date else None,
        )
        for s in status_rows
    ]
    plan = build_rule37a_plan(records, statuses)
    return plan, len(status_rows)
