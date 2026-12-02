"""IMS action planning: suggest Accept/Reject/Pending from the IMS upload + books."""

from __future__ import annotations

from recon_core.ims_actions import ImsActionPlan, suggest_ims_actions
from recon_core.models import InvoiceRecord
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID
from apps.api.models import Invoice, Period
from apps.api.services.matching import to_record


def compute_ims_plan(
    db: Session, period: Period
) -> tuple[ImsActionPlan, dict[int, InvoiceRecord]]:
    """Suggest IMS actions from the latest IMS upload and the books."""
    invoices = db.scalars(select(Invoice).where(
        Invoice.firm_id == LOCAL_FIRM_ID, Invoice.period_id == period.id)).all()
    ims_invoices = [i for i in invoices if i.source == "ims"]
    if not ims_invoices:
        raise ValueError("Upload the IMS download first (kind=ims)")
    ims_records = [to_record(i) for i in ims_invoices]
    books_records = [to_record(i) for i in invoices if i.source == "books"]
    # to_record leaves period empty; the suggester needs it for follow-up
    # messages, so patch it from the period row before computing.
    for record in ims_records + books_records:
        record.period = period.fp
    plan = suggest_ims_actions(ims_records, books_records)
    records = {r.source_row: r for r in ims_records}
    return plan, records
