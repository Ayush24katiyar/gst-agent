from __future__ import annotations

import csv
import io
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from recon_core.errors import ReconError
from recon_core.parsers import parse_supplier_3b_status
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID, get_db
from apps.api.deps import owned
from apps.api.models import Gstin, Supplier3bStatus, new_id
from apps.api.services.rule37a import rule37a_plan
from apps.api.services.serializers import record_json

router = APIRouter(prefix="/api", tags=["rule37a"])


@router.post("/gstins/{gstin_id}/rule37a/status", status_code=201)
async def upload_3b_status(
    gstin_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    owned(db, Gstin, gstin_id)
    content = await file.read()
    with tempfile.NamedTemporaryFile(
        suffix=Path(file.filename or "upload").suffix, delete=False
    ) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)
    try:
        statuses = parse_supplier_3b_status(tmp_path)
    except ReconError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        tmp_path.unlink(missing_ok=True)

    for s in statuses:
        db.add(Supplier3bStatus(
            id=new_id(), firm_id=LOCAL_FIRM_ID, gstin_id=gstin_id,
            supplier_gstin=s.supplier_gstin, supplier_name=s.supplier_name,
            fp=s.fp, status=s.status,
            filed_date=s.filed_date.isoformat() if s.filed_date else None,
        ))
    db.commit()
    return {"gstin_id": gstin_id, "records": len(statuses)}


@router.get("/gstins/{gstin_id}/rule37a")
def rule37a_tracker(gstin_id: str, db: Session = Depends(get_db)):
    gstin = owned(db, Gstin, gstin_id)
    plan, status_count = rule37a_plan(db, gstin)
    return {
        "gstin_id": gstin.id,
        "gstin": gstin.gstin,
        "status_uploaded": status_count,
        "summary": plan.summary,
        "suppliers": [
            {"gstin": s["gstin"], "name": s["name"], "state": s["state"],
             "total": s["total"], "months": s["months"], "message": s["message"]}
            for s in plan.per_supplier.values()
        ],
        "rows": [
            {"state": r.state,
             "deadline": r.deadline.isoformat() if r.deadline else None,
             "reason_codes": list(r.reason_codes), "reason": r.reason,
             "invoice": record_json(r.invoice)}
            for r in plan.rows
        ],
    }


@router.get("/gstins/{gstin_id}/rule37a/export")
def export_rule37a(gstin_id: str, db: Session = Depends(get_db)):
    gstin = owned(db, Gstin, gstin_id)
    plan, _ = rule37a_plan(db, gstin)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["State", "Supplier GSTIN", "Supplier Name", "Document Number",
                     "Document Date", "Period", "Taxable Value", "IGST", "CGST",
                     "SGST", "CESS", "Tax Total", "Deadline", "Reason"])
    for row in plan.rows:
        r = row.invoice
        writer.writerow([
            row.state, r.supplier_gstin, r.supplier_name or "",
            r.invoice_number, r.invoice_date.isoformat(), r.period,
            float(r.taxable_value), float(r.igst), float(r.cgst),
            float(r.sgst), float(r.cess), float(r.tax_total),
            row.deadline.isoformat() if row.deadline else "", row.reason,
        ])
    return Response(content=out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition":
                             "attachment; filename=rule37a.csv"})
