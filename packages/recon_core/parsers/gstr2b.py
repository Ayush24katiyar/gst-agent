"""Parser for GSTR-2B JSON in both public envelope variants.

Variant A (portal download): {chksum, data{gstin, rtnprd, version, gendt, docdata}}
Variant B (GSTN API docs):    {gstin, fp, data{docdata}}

Tax heads appear either as igst/cgst/sgst/cess or as iamt/camt/samt/csamt, and
line items as `items` or `itms[].itm_det`. See docs/reference/schema_samples/.
Error messages contain only key and table names, never client values.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from recon_core.errors import FileFormatError, InvalidValueError, WrongPeriodError
from recon_core.models import InvoiceRecord
from recon_core.normalise import normalise_gstin, normalise_invoice_number

TABLE_DOC_KEYS = {"b2b": "inv", "b2ba": "inv", "cdnr": "nt", "cdnra": "nt", "isd": "doclist"}
IMPORT_TABLES = {"impg", "impgsez"}


def _first(mapping: Any, *keys: str, default: Any = None) -> Any:
    for key in keys:
        if isinstance(mapping, dict) and key in mapping:
            return mapping[key]
    return default


def _dec(value: object, field: str) -> Decimal:
    try:
        result = Decimal(str(value if value not in (None, "") else 0))
    except Exception as exc:
        raise InvalidValueError(f"Non-numeric value for {field}") from exc
    if result < 0:
        raise InvalidValueError(f"Negative value for {field}")
    return result


def _date(value: object, field: str) -> date:
    try:
        return datetime.strptime(str(value), "%d-%m-%Y").date()
    except (TypeError, ValueError) as exc:
        raise FileFormatError(f"Bad date format for {field}; expected DD-MM-YYYY") from exc


def _tax_totals(doc: Any) -> tuple[Decimal, Decimal, Decimal, Decimal, Decimal]:
    taxable = igst = cgst = sgst = cess = Decimal(0)
    items = _first(doc, "items", "itms", default=[]) or []
    for item in items:
        detail = _first(item, "itm_det", default=item)
        taxable += _dec(_first(detail, "txval", default=0), "txval")
        igst += _dec(_first(detail, "igst", "iamt", default=0), "igst")
        cgst += _dec(_first(detail, "cgst", "camt", default=0), "cgst")
        sgst += _dec(_first(detail, "sgst", "samt", default=0), "sgst")
        cess += _dec(_first(detail, "cess", "csamt", default=0), "cess")
    return taxable, igst, cgst, sgst, cess


def _flat_taxes(doc: Any) -> tuple[Decimal, Decimal, Decimal, Decimal, Decimal]:
    return (
        _dec(_first(doc, "txval", default=0), "txval"),
        _dec(_first(doc, "igst", "iamt", default=0), "igst"),
        _dec(_first(doc, "cgst", "camt", default=0), "cgst"),
        _dec(_first(doc, "sgst", "samt", default=0), "sgst"),
        _dec(_first(doc, "cess", "csamt", default=0), "cess"),
    )


def _document_type(table: str, doc: Any) -> str:
    if table in {"cdnr", "cdnra"}:
        code = str(_first(doc, "typ", "ntty", default="C"))
        return {"C": "credit note", "D": "debit note"}.get(code, "credit note")
    return "invoice"


def _envelope(raw: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Return (period, docdata) for both envelope variants."""
    if "data" not in raw or not isinstance(raw["data"], dict):
        raise FileFormatError("Missing top-level 'data' envelope")
    payload = raw["data"]
    if "rtnprd" in payload:
        period = str(payload["rtnprd"])
    elif "fp" in raw:
        period = str(raw["fp"])
    else:
        raise FileFormatError("Missing required period key: rtnprd or fp")
    docdata = payload.get("docdata")
    if not isinstance(docdata, dict):
        raise FileFormatError("Missing or invalid 'docdata'")
    return period, docdata


def parse_gstr2b(path: str | Path, expected_period: str | None = None) -> list[InvoiceRecord]:
    """Parse a 2B JSON file into internal invoice records, in file order."""
    source_path = Path(path)
    try:
        raw = json.loads(source_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise FileFormatError("File is empty or not valid JSON") from exc
    if not isinstance(raw, dict):
        raise FileFormatError("Top-level JSON must be an object")

    period, docdata = _envelope(raw)
    if expected_period is not None and period != expected_period:
        raise WrongPeriodError(f"File period {period} does not match the selected period")

    records: list[InvoiceRecord] = []
    row = 0
    for table, blocks in docdata.items():
        if table in IMPORT_TABLES:
            for block in blocks or []:
                entries = block.get("boe", []) if isinstance(block, dict) and "boe" in block else [block]
                for entry in entries:
                    row += 1
                    number = str(_first(entry, "benum", "boenum", "boe_num", "docnum", default=""))
                    taxable, igst, cgst, sgst, cess = _tax_totals(entry)
                    if not entry.get("items") and not entry.get("itms"):
                        taxable, igst, cgst, sgst, cess = _flat_taxes(entry)
                    records.append(InvoiceRecord(
                        supplier_gstin="", supplier_name=None,
                        invoice_number=number, invoice_number_normalised=normalise_invoice_number(number),
                        invoice_date=_date(_first(entry, "bedt", "boedt", "dt", "idt"), "bill of entry date"),
                        taxable_value=taxable, igst=igst, cgst=cgst, sgst=sgst, cess=cess,
                        document_type="invoice", period=period, source="2B",
                        source_file=source_path.name, source_row=row, table=table,
                    ))
            continue

        if table not in TABLE_DOC_KEYS:
            raise FileFormatError(f"Unknown 2B table: {table}")
        doc_key = TABLE_DOC_KEYS[table]
        for block in blocks or []:
            gstin = normalise_gstin(str(_first(block, "ctin", default="")))
            name = _first(block, "trdnm", "trade_name")
            for doc in block.get(doc_key, []) or []:
                row += 1
                number_key: tuple[str, ...]
                date_key: tuple[str, ...]
                if table == "isd":
                    number_key, date_key = ("docnum",), ("docdt", "dt")
                elif table in {"cdnr", "cdnra"}:
                    number_key, date_key = ("ntnum", "nt_num"), ("dt", "idt")
                else:
                    number_key, date_key = ("inum",), ("dt", "idt")
                number = str(_first(doc, *number_key, default=""))
                taxable, igst, cgst, sgst, cess = _tax_totals(doc)
                if table == "isd" and not doc.get("items") and not doc.get("itms"):
                    taxable, igst, cgst, sgst, cess = _flat_taxes(doc)
                records.append(InvoiceRecord(
                    supplier_gstin=gstin, supplier_name=str(name) if name else None,
                    invoice_number=number, invoice_number_normalised=normalise_invoice_number(number),
                    invoice_date=_date(_first(doc, *date_key), "document date"),
                    taxable_value=taxable, igst=igst, cgst=cgst, sgst=sgst, cess=cess,
                    document_type=_document_type(table, doc), period=period, source="2B",
                    source_file=source_path.name, source_row=row, table=table,
                    reversal=_first(doc, "rev"), itc_available=_first(doc, "itcavl"),
                ))
    return records
