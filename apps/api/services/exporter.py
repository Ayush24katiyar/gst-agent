"""CSV export of mismatch items, enriched with the source document."""

from __future__ import annotations

import csv
import io
from collections.abc import Sequence

from apps.api.models import Invoice, MismatchItem

HEADER = ["id", "bucket", "status", "owner", "due_date", "notes",
          "supplier_gstin", "supplier_name", "invoice_number", "invoice_date",
          "taxable_value", "igst", "cgst", "sgst", "cess"]


def items_to_csv(
    items: Sequence[MismatchItem],
    invoices: dict[str, Invoice] | None = None,
) -> str:
    invoices = invoices or {}
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(HEADER)
    for item in items:
        two_b = invoices.get(item.two_b_invoice_id) if item.two_b_invoice_id else None
        books = [invoices[i] for i in (item.books_invoice_ids or []) if i in invoices]
        ref = two_b or (books[0] if books else None)
        writer.writerow([
            item.id, item.bucket, item.status, item.owner or "", item.due_date or "",
            item.notes or "",
            ref.supplier_gstin if ref else "",
            ref.supplier_name if ref else "",
            ref.invoice_number if ref else "",
            ref.invoice_date if ref else "",
            ref.taxable_value if ref else "",
            ref.igst if ref else "", ref.cgst if ref else "",
            ref.sgst if ref else "", ref.cess if ref else "",
        ])
    return out.getvalue()
