"""Request/response contracts for the stateless compute API.

The browser owns all data. These models describe the records it sends in and
the shapes it gets back; nothing is persisted server-side.
"""

from __future__ import annotations

from pydantic import BaseModel, Field
from recon_core.matcher import Decision
from recon_core.models import InvoiceRecord


def record_json(record: InvoiceRecord) -> dict:
    """Serialise an invoice record for the UI (floats, ISO dates)."""
    return {
        "supplier_gstin": record.supplier_gstin,
        "supplier_name": record.supplier_name,
        "invoice_number": record.invoice_number,
        "invoice_number_normalised": record.invoice_number_normalised,
        "invoice_date": record.invoice_date.isoformat(),
        "taxable_value": float(record.taxable_value),
        "igst": float(record.igst),
        "cgst": float(record.cgst),
        "sgst": float(record.sgst),
        "cess": float(record.cess),
        "document_type": record.document_type,
        "table_name": record.table,
        "source_file": record.source_file,
        "itc_available": record.itc_available,
        "ims_action": record.ims_action,
        "source": record.source,
        "source_row": record.source_row,
        "period": record.period,
    }


def decision_json(decision: Decision) -> dict:
    return {
        "two_b_row": decision.two_b_row,
        "books_rows": list(decision.books_rows),
        "bucket": decision.bucket,
        "tier": decision.tier,
        "score": decision.score,
        "reason_codes": list(decision.reason_codes),
        "reason": decision.reason,
        "confidence": decision.confidence,
    }


class MatchRequest(BaseModel):
    two_b: list[InvoiceRecord]
    books: list[InvoiceRecord]


class ImsRequest(BaseModel):
    gstin: str = ""
    period_fp: str
    ims: list[InvoiceRecord]
    books: list[InvoiceRecord]


class StatusRow(BaseModel):
    supplier_gstin: str
    supplier_name: str | None = None
    fp: str
    status: str
    filed_date: str | None = None


class Rule37aRequest(BaseModel):
    gstin: str = ""
    books: list[InvoiceRecord]
    statuses: list[StatusRow] = Field(default_factory=list)


class ClaimRequest(BaseModel):
    two_b: list[InvoiceRecord]
    planned_credit: float


class ItemExportRow(BaseModel):
    id: str = ""
    bucket: str
    status: str
    owner: str | None = None
    due_date: str | None = None
    notes: str | None = None
    two_b: InvoiceRecord | None = None
    books: list[InvoiceRecord] = Field(default_factory=list)


class ItemsExportRequest(BaseModel):
    items: list[ItemExportRow]
