from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from recon_core.errors import ReconError
from recon_core.parsers import parse_gstr2b, parse_ims, parse_purchase_register
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID, get_db
from apps.api.deps import LOCAL_USER, owned
from apps.api.models import Invoice, Period, Upload, new_id

router = APIRouter(prefix="/api", tags=["uploads"])


@router.post("/periods/{period_id}/uploads", status_code=201)
async def upload_file(
    period_id: str,
    kind: str = Query(pattern="^(2b|books|ims)$"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    period = owned(db, Period, period_id)
    content = await file.read()
    checksum = hashlib.sha256(content).hexdigest()
    with tempfile.NamedTemporaryFile(suffix=Path(file.filename or "upload").suffix, delete=False) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)
    try:
        if kind == "2b":
            records = parse_gstr2b(tmp_path, expected_period=period.fp)
        elif kind == "ims":
            records = parse_ims(tmp_path, expected_period=period.fp)
        else:
            records = parse_purchase_register(tmp_path)
    except ReconError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        tmp_path.unlink(missing_ok=True)

    upload = Upload(
        id=new_id(), firm_id=LOCAL_FIRM_ID, period_id=period_id, kind=kind,
        filename=file.filename or "upload", checksum=checksum,
        uploaded_by=LOCAL_USER, content=content,
    )
    db.add(upload)
    # Insert the parent row first: Postgres enforces invoices.upload_id -> uploads.id,
    # whereas SQLite silently allowed the old ordering.
    db.flush()
    for record in records:
        db.add(Invoice(
            id=new_id(), firm_id=LOCAL_FIRM_ID, period_id=period_id, upload_id=upload.id,
            source=record.source, source_row=record.source_row,
            supplier_gstin=record.supplier_gstin, supplier_name=record.supplier_name,
            invoice_number=record.invoice_number,
            invoice_number_normalised=record.invoice_number_normalised,
            invoice_date=record.invoice_date.isoformat(),
            taxable_value=float(record.taxable_value), igst=float(record.igst),
            cgst=float(record.cgst), sgst=float(record.sgst), cess=float(record.cess),
            document_type=record.document_type, table_name=record.table,
            itc_available=record.itc_available, ims_action=record.ims_action,
        ))
    db.commit()
    return {"upload_id": upload.id, "records": len(records), "checksum": checksum}
