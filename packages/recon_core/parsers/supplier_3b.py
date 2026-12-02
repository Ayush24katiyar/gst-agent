"""Parser for the supplier GSTR-3B filing-status list (Rule 37A input).

CAs build this list from the GST portal (search supplier GSTINs, check the
GSTR-3B filing status month by month) and export it as Excel/CSV. Columns are
resolved by alias, so the exact portal naming does not matter.

Expected columns:

- GSTIN of Supplier / Supplier GSTIN / ctin
- Trade/Legal Name / Supplier Name
- Return Period / Period / fp / Month      (MMYYYY, e.g. 112025)
- GSTR-3B Status / 3B Status / Filing Status / Status   (Filed | Not Filed)
- Filing Date / Filed Date / Date of Filing             (optional)

Error messages contain only column names, never client values.
"""

from __future__ import annotations

import csv
from datetime import date, datetime
from pathlib import Path
from typing import Any

from recon_core.errors import (
    FileFormatError,
    InvalidValueError,
    MissingColumnError,
)
from recon_core.normalise import normalise_gstin
from recon_core.rule37a import Supplier3bStatus

CANONICAL = {
    "gstin": ["gstin of supplier", "supplier gstin", "gstin", "ctin"],
    "name": ["trade/legal name", "trade name", "supplier name"],
    "fp": ["return period", "period", "fp", "month", "return period (mmyyyy)"],
    "status": ["gstr-3b status", "3b status", "filing status", "gstr 3b status", "status"],
    "filed_date": ["filing date", "filed date", "date of filing", "3b filing date"],
}

REQUIRED = ("gstin", "fp", "status")

_FILED = {"FILED", "FILED (LATE)", "FILED LATE", "Y", "YES", "F"}
_NOT_FILED = {"NOT FILED", "NOTFILED", "NOT-FILED", "NO", "N", "NOT YET FILED"}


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


def _status(value: object) -> str:
    text = str(value or "").strip().upper()
    if text in _FILED:
        return "filed"
    if text in _NOT_FILED:
        return "not_filed"
    raise InvalidValueError("Unrecognised value in status column; expected Filed or Not Filed")


def _fp(value: object) -> str:
    text = str(value or "").strip()
    digits = "".join(ch for ch in text if ch.isdigit())
    if len(digits) != 6:
        raise InvalidValueError("Return period must be MMYYYY")
    return digits


def _filed_date(value: object) -> date | None:
    text = str(value or "").strip()
    if not text:
        return None
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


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
    raise FileFormatError("Unsupported status file format; expected .csv or .xlsx")


def parse_supplier_3b_status(path: str | Path) -> list[Supplier3bStatus]:
    """Parse a supplier GSTR-3B filing-status Excel/CSV into status rows."""
    source_path = Path(path)
    rows = _read_rows(source_path)
    if not rows:
        raise FileFormatError("Status file is empty")

    columns: dict[str, int] | None = None
    for row in rows[:12]:
        try:
            columns = resolve_columns(list(row))
            break
        except MissingColumnError:
            continue
    if columns is None:
        raise MissingColumnError("No header row with the required columns was found")

    statuses: list[Supplier3bStatus] = []
    for row in rows[1:]:
        if len([c for c in row if str(c or "").strip()]) < 2:
            continue  # section label or filler row

        def cell(field: str, current_row: list[object] = row) -> object:
            index = columns.get(field)
            return current_row[index] if index is not None and index < len(current_row) else ""

        statuses.append(Supplier3bStatus(
            supplier_gstin=normalise_gstin(str(cell("gstin") or "")),
            supplier_name=str(cell("name") or "").strip() or None,
            fp=_fp(cell("fp")),
            status=_status(cell("status")),
            filed_date=_filed_date(cell("filed_date")),
        ))
    return statuses
