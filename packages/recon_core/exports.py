"""CSV export of mismatch items.

Pure formatting: the caller passes the already-serialised rows (the browser
owns the data), so this module has no ORM or HTTP dependency.
"""

from __future__ import annotations

import csv
import io

HEADER = ["id", "bucket", "status", "owner", "due_date", "notes",
          "supplier_gstin", "supplier_name", "invoice_number", "invoice_date",
          "taxable_value", "igst", "cgst", "sgst", "cess"]

__all__ = ["HEADER", "items_to_csv"]


def items_to_csv(items: list[dict]) -> str:
    """Render mismatch items to CSV.

    Each item is a plain dict with ``bucket``, ``status``, ``owner``,
    ``due_date``, ``notes``, ``two_b`` (record dict | None) and ``books``
    (list of record dicts).
    """
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(HEADER)
    for item in items:
        two_b = item.get("two_b")
        books = item.get("books") or []
        ref = two_b or (books[0] if books else None)
        writer.writerow([
            item.get("id", ""),
            item.get("bucket", ""),
            item.get("status", ""),
            item.get("owner") or "",
            item.get("due_date") or "",
            item.get("notes") or "",
            (ref or {}).get("supplier_gstin", ""),
            (ref or {}).get("supplier_name") or "",
            (ref or {}).get("invoice_number", ""),
            (ref or {}).get("invoice_date", ""),
            (ref or {}).get("taxable_value", ""),
            (ref or {}).get("igst", ""),
            (ref or {}).get("cgst", ""),
            (ref or {}).get("sgst", ""),
            (ref or {}).get("cess", ""),
        ])
    return out.getvalue()
