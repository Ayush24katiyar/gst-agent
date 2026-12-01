"""Match-run construction. Keeps tax/matching rules out of the HTTP layer."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from recon_core.matcher import match
from recon_core.models import InvoiceRecord
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID
from apps.api.models import Invoice, MatchPair, MatchRun, MismatchItem, new_id

LOCAL_USER = "local"


def to_record(invoice: Invoice) -> InvoiceRecord:
    return InvoiceRecord(
        supplier_gstin=invoice.supplier_gstin, supplier_name=invoice.supplier_name,
        invoice_number=invoice.invoice_number,
        invoice_number_normalised=invoice.invoice_number_normalised,
        invoice_date=date.fromisoformat(invoice.invoice_date),
        taxable_value=Decimal(str(invoice.taxable_value)),
        igst=Decimal(str(invoice.igst)), cgst=Decimal(str(invoice.cgst)),
        sgst=Decimal(str(invoice.sgst)), cess=Decimal(str(invoice.cess)),
        document_type=invoice.document_type, period="", source=invoice.source,
        source_file="", source_row=invoice.source_row, table=invoice.table_name,
        itc_available=invoice.itc_available,
    )


def run_matching(db: Session, period_id: str, *, created_by: str = LOCAL_USER) -> dict:
    invoices = db.scalars(select(Invoice).where(
        Invoice.firm_id == LOCAL_FIRM_ID, Invoice.period_id == period_id)).all()
    rows = {i.source_row: i.id for i in invoices}
    result = match([to_record(i) for i in invoices if i.source == "2B"],
                   [to_record(i) for i in invoices if i.source == "books"])

    run = MatchRun(id=new_id(), firm_id=LOCAL_FIRM_ID, period_id=period_id,
                   created_by=created_by, document_count=len(invoices))
    db.add(run)
    for decision in result.decisions:
        pair = MatchPair(
            id=new_id(), firm_id=LOCAL_FIRM_ID, run_id=run.id,
            two_b_invoice_id=rows.get(decision.two_b_row),
            books_invoice_ids=[rows[r] for r in decision.books_rows if r in rows],
            bucket=decision.bucket, tier=decision.tier, score=decision.score,
            reason_codes=list(decision.reason_codes), reason=decision.reason,
            confidence=decision.confidence,
        )
        db.add(pair)
        if decision.bucket != "matched":
            db.add(MismatchItem(id=new_id(), firm_id=LOCAL_FIRM_ID, period_id=period_id,
                                run_id=run.id, pair_id=pair.id, bucket=decision.bucket, status="open"))
    for row in result.books_only + result.two_b_only:
        bucket = "books_only" if row in result.books_only else "2b_only"
        db.add(MismatchItem(id=new_id(), firm_id=LOCAL_FIRM_ID, period_id=period_id,
                            run_id=run.id, bucket=bucket, status="open"))
    db.commit()
    return {
        "run_id": run.id,
        "decisions": len(result.decisions),
        "review_queue": len(result.review_queue),
        "items": db.query(MismatchItem).filter(MismatchItem.run_id == run.id).count(),
    }
