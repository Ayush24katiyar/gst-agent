"""File parsing: multipart upload in, normalised records out. Nothing stored."""

from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, File, Query, UploadFile
from recon_core.parsers import (
    parse_gstr2b,
    parse_ims,
    parse_purchase_register,
    parse_supplier_3b_status,
)

from apps.api.schemas.contracts import record_json

router = APIRouter(prefix="/api", tags=["parse"])


async def _write_temp(file: UploadFile) -> tuple[bytes, str, Path]:
    content = await file.read()
    checksum = hashlib.sha256(content).hexdigest()
    with tempfile.NamedTemporaryFile(
        suffix=Path(file.filename or "upload").suffix, delete=False
    ) as tmp:
        tmp.write(content)
        path = Path(tmp.name)
    return content, checksum, path


@router.post("/parse/file")
async def parse_file(
    kind: Literal["2b", "books", "ims"] = Query(...),
    expected_period: str | None = Query(None),
    file: UploadFile = File(...),
):
    _content, checksum, path = await _write_temp(file)
    try:
        if kind == "2b":
            records = parse_gstr2b(path, expected_period=expected_period)
        elif kind == "ims":
            records = parse_ims(path, expected_period=expected_period)
        else:
            records = parse_purchase_register(path, expected_period=expected_period)
    finally:
        path.unlink(missing_ok=True)

    if expected_period:
        for record in records:
            record.period = expected_period
    return {
        "checksum": checksum,
        "count": len(records),
        "records": [record_json(record) for record in records],
    }


@router.post("/parse/status3b")
async def parse_status3b(file: UploadFile = File(...)):
    _content, checksum, path = await _write_temp(file)
    try:
        statuses = parse_supplier_3b_status(path)
    finally:
        path.unlink(missing_ok=True)

    return {
        "checksum": checksum,
        "count": len(statuses),
        "records": [
            {
                "supplier_gstin": s.supplier_gstin,
                "supplier_name": s.supplier_name,
                "fp": s.fp,
                "status": s.status,
                "filed_date": s.filed_date.isoformat() if s.filed_date else None,
            }
            for s in statuses
        ],
    }
