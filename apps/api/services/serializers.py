"""JSON serialisation of database rows for the HTTP layer.

Kept in one module so every router returns the same shapes and the UI can rely on
a single contract.
"""

from __future__ import annotations

from decimal import Decimal

from recon_core.models import InvoiceRecord
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID
from apps.api.models import Invoice, MatchPair, MatchRun, MismatchItem


def invoice_json(i: Invoice) -> dict:
    return {
        "id": i.id, "source": i.source, "source_row": i.source_row,
        "supplier_gstin": i.supplier_gstin, "supplier_name": i.supplier_name,
        "invoice_number": i.invoice_number,
        "invoice_number_normalised": i.invoice_number_normalised,
        "invoice_date": i.invoice_date,
        "taxable_value": float(i.taxable_value), "igst": float(i.igst),
        "cgst": float(i.cgst), "sgst": float(i.sgst), "cess": float(i.cess),
        "document_type": i.document_type, "table_name": i.table_name,
        "itc_available": i.itc_available, "ims_action": i.ims_action,
    }


def pair_json(p: MatchPair, invoices: dict[str, Invoice]) -> dict:
    two_b = invoices.get(p.two_b_invoice_id) if p.two_b_invoice_id else None
    books = [invoices[i] for i in (p.books_invoice_ids or []) if i in invoices]
    return {
        "id": p.id, "bucket": p.bucket, "tier": p.tier, "score": p.score,
        "reason_codes": p.reason_codes, "reason": p.reason, "confidence": p.confidence,
        "two_b": invoice_json(two_b) if two_b else None,
        "books": [invoice_json(b) for b in books],
    }


def item_json(item: MismatchItem, pairs: dict[str, MatchPair],
              invoices: dict[str, Invoice]) -> dict:
    pair = pairs.get(item.pair_id) if item.pair_id else None
    two_b = invoices.get(item.two_b_invoice_id) if item.two_b_invoice_id else None
    books = [invoices[i] for i in (item.books_invoice_ids or []) if i in invoices]
    return {
        "id": item.id, "bucket": item.bucket, "status": item.status,
        "owner": item.owner, "due_date": item.due_date, "notes": item.notes,
        "created_at": item.created_at.isoformat(),
        "pair": pair_json(pair, invoices) if pair else None,
        "two_b": invoice_json(two_b) if two_b else None,
        "books": [invoice_json(b) for b in books],
    }


def period_invoices(db: Session, period_id: str) -> dict[str, Invoice]:
    rows = db.scalars(select(Invoice).where(
        Invoice.firm_id == LOCAL_FIRM_ID, Invoice.period_id == period_id)).all()
    return {i.id: i for i in rows}


def period_pairs(db: Session, period_id: str) -> dict[str, MatchPair]:
    rows = db.scalars(select(MatchPair).join(MatchRun).where(
        MatchPair.firm_id == LOCAL_FIRM_ID, MatchRun.period_id == period_id)).all()
    return {p.id: p for p in rows}


def safe_amount(invoices: list[Invoice]) -> float:
    """ITC supported by 2B: every 2B row whose itc_available is not 'N'."""
    total = sum((Decimal(str(i.igst)) + Decimal(str(i.cgst)) + Decimal(str(i.sgst))
                 + Decimal(str(i.cess))
                 for i in invoices if i.source == "2B" and i.itc_available != "N"),
                Decimal(0))
    return float(total)


def record_json(record: InvoiceRecord) -> dict:
    return {
        "supplier_gstin": record.supplier_gstin, "supplier_name": record.supplier_name,
        "invoice_number": record.invoice_number,
        "invoice_date": record.invoice_date.isoformat(),
        "taxable_value": float(record.taxable_value), "igst": float(record.igst),
        "cgst": float(record.cgst), "sgst": float(record.sgst),
        "cess": float(record.cess), "document_type": record.document_type,
        "period": record.period,
    }
