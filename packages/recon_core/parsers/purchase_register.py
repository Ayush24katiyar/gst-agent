"""Parser for Excel/CSV purchase registers with a column-mapping step.

The canonical names are those of the official GST portal
PurchaseRegister_Template_v2.4.xlsx (docs/reference/official_templates/).
"""

from __future__ import annotations

import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from recon_core.errors import (
    DuplicateRowError,
    FileFormatError,
    InvalidValueError,
    MissingColumnError,
)
from recon_core.models import InvoiceRecord
from recon_core.normalise import normalise_gstin, normalise_invoice_number

CANONICAL = {
    "gstin": ["gstin of supplier/eco", "gstin of supplier", "supplier gstin", "ctin"],
    "name": ["trade/legal name", "supplier name", "trade name"],
    "supply_type": ["type of inward supplies"],
    "doc_type": ["document type"],
    "number": ["document number", "invoice number", "invoice no", "inv no", "bill no"],
    "date": ["document date", "invoice date", "inv date"],
    "taxable": ["taxable value (₹)", "taxable value (inr)", "taxable value", "taxable"],
    "igst": ["integrated tax (₹)", "integrated tax (inr)", "integrated tax", "igst"],
    "cgst": ["central tax (₹)", "central tax (inr)", "central tax", "cgst"],
    "sgst": ["state/ ut tax (₹)", "state/ut tax (inr)", "state/ ut tax", "sgst"],
    "cess": ["cess (₹)", "cess (inr)", "cess"],
}

REQUIRED = ("gstin", "doc_type", "number", "date", "taxable")


def _norm_header(value: object) -> str:
    return str(value or "").strip().lower().replace("*", "").strip()


def resolve_columns(header: list[object]) -> dict[str, int]:
    """Map canonical field names to column indexes using aliases."""
    lowered = [_norm_header(h) for h in header]
    resolved: dict[str, int] = {}
    for field, aliases in CANONICAL.items():
        for index, cell in enumerate(lowered):
            if cell in aliases:
                resolved[field] = index
                break
    missing = [f for f in REQUIRED if f not in resolved]
    if missing:
        raise MissingColumnError(f"Missing required columns: {', '.join(sorted(missing))}")
    return resolved


def _money(value: object, field: str) -> Decimal:
    text = str(value or "").strip().replace(",", "").replace("₹", "")
    if not text:
        return Decimal(0)
    try:
        result = Decimal(text)
    except InvalidOperation as exc:
        raise InvalidValueError(f"Non-numeric value in {field} column") from exc
    if result < 0:
        raise InvalidValueError(f"Negative value in {field} column")
    return result


def _date(value: object) -> date:
    text = str(value or "").strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise FileFormatError("Bad date format in document date column; expected DD/MM/YYYY")


def _read_rows(path: Path) -> list[list[Any]]:
    if path.suffix.lower() == ".csv":
        with path.open("r", newline="", encoding="utf-8-sig") as fh:
            return [list(row) for row in csv.reader(fh)]
    if path.suffix.lower() in {".xlsx", ".xlsm"}:
        from openpyxl import load_workbook
        wb = load_workbook(path, read_only=True, data_only=True)
        rows = [list(row) for row in wb.worksheets[0].iter_rows(values_only=True)]
        wb.close()
        return rows
    raise FileFormatError("Unsupported purchase register format; expected .csv or .xlsx")


def parse_purchase_register(
    path: str | Path,
    expected_period: str | None = None,
    column_map: dict[str, int] | None = None,
    *,
    strict_duplicates: bool = False,
    strict_gstin: bool = False,
) -> list[InvoiceRecord]:
    path = Path(path)
    source_file = path.name
    rows = _read_rows(path)
    if not rows:
        raise FileFormatError("Purchase register is empty")

    # The official template has metadata rows above the header; find the header row.
    header_index = None
    if column_map is None:
        for index, row in enumerate(rows[:12]):
            try:
                column_map = resolve_columns(list(row))
                header_index = index
                break
            except MissingColumnError:
                continue
        if column_map is None:
            raise MissingColumnError("No header row with the required columns was found")
    else:
        header_index = 0

    assert header_index is not None
    columns = column_map
    records: list[InvoiceRecord] = []
    seen: set[tuple[str, str, str, Decimal]] = set()
    for offset, row in enumerate(rows[header_index + 1:], start=header_index + 2):
        if not any(str(cell or "").strip() for cell in row):
            continue  # blank rows are ignored, not silently accepted as data
        def cell(field: str, current_row: list[object] = row) -> object:
            index = columns.get(field)
            return current_row[index] if index is not None and index < len(current_row) else ""

        gstin = normalise_gstin(str(cell("gstin") or ""))
        if not gstin and strict_gstin:
            raise InvalidValueError("Missing GSTIN in a data row")
        # Bills of entry legitimately have no supplier GSTIN, so empty is allowed.
        number = str(cell("number") or "").strip()
        doc_date = _date(cell("date"))
        taxable = _money(cell("taxable"), "taxable value")
        key = (gstin, number, doc_date.isoformat(), taxable)
        # Exact duplicates can be legitimate split lines in the books; strict mode
        # is for CA-configured imports where they must be surfaced.
        if key in seen and strict_duplicates:
            raise DuplicateRowError(f"Duplicate row at row {offset}")
        seen.add(key)

        raw_type = str(cell("doc_type") or "invoice").strip().lower()
        doc_type = "credit note" if "credit" in raw_type else "debit note" if "debit" in raw_type else "invoice"
        records.append(InvoiceRecord(
            supplier_gstin=gstin,
            supplier_name=str(cell("name") or "").strip() or None,
            invoice_number=number, invoice_number_normalised=normalise_invoice_number(number),
            invoice_date=doc_date, taxable_value=taxable,
            igst=_money(cell("igst"), "integrated tax"),
            cgst=_money(cell("cgst"), "central tax"),
            sgst=_money(cell("sgst"), "state/ ut tax"),
            cess=_money(cell("cess"), "cess"),
            document_type=doc_type, period=expected_period or "", source="books",
            source_file=source_file, source_row=offset,
        ))
    return records
