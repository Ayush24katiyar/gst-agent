"""Parser for the GST portal Invoice Management System (IMS) download.

The IMS dashboard lets a recipient download inward supplies as Excel (the
"Download" hyperlink) and the IMS offline tool accepts a JSON file. Both carry
the supplier-reported document plus the action already taken on the portal:
No Action, Accepted, Rejected or Pending.

Only accepted records become eligible ITC in GSTR-2B (generated on the 14th),
so this parser feeds the pre-2B workflow: match the register against IMS data,
suggest Accept/Reject/Pending, and act before the 14th.

Excel/CSV: columns are resolved by alias, so the exact portal column order or
naming does not matter. Section label rows ("B2B Invoices", "Credit/Debit
Notes") are skipped automatically.

JSON: accepts a flat record list or an envelope shaped like the 2B download
({data: {docdata: {table: [...]}}}) with an optional per-record action/status
field and an optional fp period.

Error messages contain only key and column names, never client values.
"""

from __future__ import annotations

import csv
import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from recon_core.errors import (
    FileFormatError,
    InvalidValueError,
    MissingColumnError,
    WrongPeriodError,
)
from recon_core.models import InvoiceRecord
from recon_core.normalise import normalise_gstin, normalise_invoice_number

CANONICAL = {
    "gstin": ["gstin of supplier", "supplier gstin", "ctin"],
    "name": ["trade/legal name", "trade name", "supplier name", "trdnm"],
    "number": [
        "invoice number", "invoice no", "inv no",
        "document number", "doc number", "credit/debit note number",
        "inum", "nt_num", "ntnum", "docnum",
    ],
    "date": ["invoice date", "document date", "inv date", "doc date", "dt"],
    "doc_type": ["document type", "doc type", "type of document"],
    "taxable": ["taxable value", "taxable value (₹)", "taxable value (inr)", "txval"],
    "igst": ["integrated tax", "integrated tax (₹)", "integrated tax (inr)", "igst", "iamt"],
    "cgst": ["central tax", "central tax (₹)", "central tax (inr)", "cgst", "camt"],
    "sgst": ["state/ut tax", "state/ ut tax", "state/ut tax (₹)", "sgst", "samt"],
    "cess": ["cess", "cess (₹)", "cess (inr)", "csamt"],
    "action": ["action taken", "current action", "action", "status", "ims action"],
    "itc_elg": ["eligibility of itc", "itc eligibility", "itc available", "eligible for itc"],
}

REQUIRED = ("gstin", "number", "date", "taxable")

_ACTION_MAP = {
    "": None, "N": None, "NA": None, "NO ACTION": None, "NOACTION": None, "NONE": None,
    "A": "A", "ACCEPT": "A", "ACCEPTED": "A",
    "R": "R", "REJECT": "R", "REJECTED": "R",
    "P": "P", "PENDING": "P",
}

_DOC_KEYS = {"inv": "invoice", "nt": "credit note", "doclist": "invoice"}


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


def _action(value: object) -> str | None:
    return _ACTION_MAP.get(str(value or "").strip().upper())


def _eligibility(value: object) -> str | None:
    text = str(value or "").strip().upper()
    if text in {"Y", "YES", "AVAILABLE", "ELIGIBLE"}:
        return "Y"
    if text in {"N", "NO", "NOT AVAILABLE", "INELIGIBLE"}:
        return "N"
    return None


def _doc_type(value: object) -> str:
    text = str(value or "").strip().lower()
    if "credit" in text:
        return "credit note"
    if "debit" in text:
        return "debit note"
    return "invoice"


def _record_from_row(
    row: list[object],
    columns: dict[str, int],
    source_file: str,
    row_number: int,
    period: str,
) -> InvoiceRecord | None:
    def cell(field: str) -> object:
        index = columns.get(field)
        return row[index] if index is not None and index < len(row) else ""

    if len([c for c in row if str(c or "").strip()]) < 2:
        return None  # section label or filler row
    gstin = normalise_gstin(str(cell("gstin") or ""))
    number = str(cell("number") or "").strip()
    if not number:
        return None  # every IMS record carries a document number
    return InvoiceRecord(
        supplier_gstin=gstin,
        supplier_name=str(cell("name") or "").strip() or None,
        invoice_number=number,
        invoice_number_normalised=normalise_invoice_number(number),
        invoice_date=_date(cell("date")),
        taxable_value=_money(cell("taxable"), "taxable value"),
        igst=_money(cell("igst"), "integrated tax"),
        cgst=_money(cell("cgst"), "central tax"),
        sgst=_money(cell("sgst"), "state/ut tax"),
        cess=_money(cell("cess"), "cess"),
        document_type=_doc_type(cell("doc_type")),
        period=period,
        source="ims",
        source_file=source_file,
        source_row=row_number,
        itc_available=_eligibility(cell("itc_elg")),
        ims_action=_action(cell("action")),
    )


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
    raise FileFormatError("Unsupported IMS format; expected .csv, .xlsx or .json")


def parse_ims_tabular(
    path: str | Path, expected_period: str | None = None
) -> list[InvoiceRecord]:
    """Parse an IMS Excel/CSV download into internal invoice records."""
    source_path = Path(path)
    rows = _read_rows(source_path)
    if not rows:
        raise FileFormatError("IMS file is empty")

    columns: dict[str, int] | None = None
    header_index = 0
    for index, row in enumerate(rows[:12]):
        try:
            columns = resolve_columns(list(row))
            header_index = index
            break
        except MissingColumnError:
            continue
    if columns is None:
        raise MissingColumnError("No header row with the required columns was found")

    records: list[InvoiceRecord] = []
    for offset, row in enumerate(rows[header_index + 1:], start=header_index + 2):
        record = _record_from_row(
            list(row), columns, source_path.name, offset, expected_period or ""
        )
        if record is not None:
            records.append(record)
    return records


def _json_period(raw: dict[str, Any]) -> str | None:
    if isinstance(raw.get("data"), dict):
        period = raw["data"].get("rtnprd")
        if period is not None:
            return str(period)
    if "fp" in raw:
        return str(raw["fp"])
    return None


def _json_action(doc: dict[str, Any]) -> str | None:
    for key in ("action", "status", "act", "st"):
        if key in doc:
            return _action(doc[key])
    return None


def _flat_json_record(
    doc: dict[str, Any], source_file: str, row: int, period: str
) -> InvoiceRecord:
    def first(*keys: str, default: Any = None) -> Any:
        for key in keys:
            if key in doc:
                return doc[key]
        return default

    number = str(first("inum", "ntnum", "nt_num", "docnum", "doc_num",
                       "invoice_number", "document_number", default=""))
    doc_type = _doc_type(first("typ", "document_type", default="invoice"))
    action = _json_action(doc)
    return InvoiceRecord(
        supplier_gstin=normalise_gstin(str(first("ctin", "supplier_gstin", default=""))),
        supplier_name=first("trdnm", "trade_name", "supplier_name"),
        invoice_number=number,
        invoice_number_normalised=normalise_invoice_number(number),
        invoice_date=_date(first("dt", "idt", "docdt", "invoice_date", "document_date")),
        taxable_value=_money(first("txval", "taxable_value", default=0), "txval"),
        igst=_money(first("igst", "iamt", default=0), "igst"),
        cgst=_money(first("cgst", "camt", default=0), "cgst"),
        sgst=_money(first("sgst", "samt", default=0), "sgst"),
        cess=_money(first("cess", "csamt", default=0), "cess"),
        document_type=doc_type,
        period=period,
        source="ims",
        source_file=source_file,
        source_row=row,
        itc_available=_eligibility(first("itc_elg", "itc_available", "eligibility", default=None)),
        ims_action=action,
    )


def _iter_json_documents(raw: Any) -> Any:
    """Yield flat document dicts from any plausible IMS JSON shape."""
    if isinstance(raw, list):
        for doc in raw:
            if isinstance(doc, dict):
                yield doc
        return
    if not isinstance(raw, dict):
        return
    if isinstance(raw.get("records"), list):
        for doc in raw["records"]:
            if isinstance(doc, dict):
                yield doc
        return
    data = raw.get("data")
    if isinstance(data, list):
        for doc in data:
            if isinstance(doc, dict):
                yield doc
        return
    if isinstance(data, dict) and isinstance(data.get("docdata"), dict):
        for blocks in data["docdata"].values():
            for block in blocks or []:
                if not isinstance(block, dict):
                    continue
                for key, value in block.items():
                    if key in _DOC_KEYS and isinstance(value, list):
                        for doc in value:
                            if isinstance(doc, dict):
                                yield doc


def parse_ims_json(
    path: str | Path, expected_period: str | None = None
) -> list[InvoiceRecord]:
    """Parse an IMS offline-tool / GSP JSON into internal invoice records."""
    source_path = Path(path)
    try:
        raw = json.loads(source_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise FileFormatError("File is empty or not valid JSON") from exc

    period = _json_period(raw) if isinstance(raw, dict) else None
    if expected_period is not None and period is not None and period != expected_period:
        raise WrongPeriodError(f"File period {period} does not match the selected period")

    records: list[InvoiceRecord] = []
    for row, doc in enumerate(_iter_json_documents(raw), start=1):
        records.append(_flat_json_record(doc, source_path.name, row, period or expected_period or ""))
    return records


def parse_ims(path: str | Path, expected_period: str | None = None) -> list[InvoiceRecord]:
    """Parse an IMS download in Excel, CSV or JSON form."""
    source_path = Path(path)
    if source_path.suffix.lower() == ".json":
        return parse_ims_json(source_path, expected_period)
    return parse_ims_tabular(source_path, expected_period)
