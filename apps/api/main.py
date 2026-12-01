"""FastAPI resolution workspace (Phase 3).

Tenant isolation: firm_id is taken from the authenticated token and every query is
filtered by it. The audit log has no update or delete route.
"""

from __future__ import annotations

import csv
import hashlib
import io
import tempfile
from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from recon_core.matcher import match
from recon_core.models import InvoiceRecord
from recon_core.parsers import parse_gstr2b, parse_purchase_register
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from apps.api.auth import (
    current_user,
    issue_token,
    require_write,
    verify_password,
)
from apps.api.db import Base, engine, get_db
from apps.api.models import (
    Claim,
    Client,
    Gstin,
    Invoice,
    ItemEvent,
    MatchPair,
    MatchRun,
    MismatchItem,
    Period,
    Upload,
    User,
    new_id,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="GST ITC Resolution Workspace", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def owned(db: Session, model, object_id: str, firm_id: str):
    obj = db.get(model, object_id)
    if obj is None or obj.firm_id != firm_id:
        raise HTTPException(status_code=404, detail="Not found")
    return obj


# ---------- auth ----------

@app.post("/api/auth/token")
def login(body: dict, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == body.get("username", "")))
    if user is None or not verify_password(body.get("password", ""), user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"token": issue_token(user, db), "role": user.role, "firm_id": user.firm_id}


# ---------- firm/client/period structure ----------

@app.post("/api/clients", status_code=201)
def create_client(body: dict, user: User = Depends(require_write), db: Session = Depends(get_db)):
    client = Client(id=new_id(), firm_id=user.firm_id, name=body["name"])
    db.add(client)
    db.commit()
    return {"id": client.id, "name": client.name}


@app.get("/api/clients")
def list_clients(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Client).where(Client.firm_id == user.firm_id)).all()
    return [{"id": c.id, "name": c.name} for c in rows]


@app.post("/api/clients/{client_id}/gstins", status_code=201)
def add_gstin(client_id: str, body: dict, user: User = Depends(require_write), db: Session = Depends(get_db)):
    owned(db, Client, client_id, user.firm_id)
    gstin = Gstin(id=new_id(), firm_id=user.firm_id, client_id=client_id, gstin=body["gstin"])
    db.add(gstin)
    db.commit()
    return {"id": gstin.id, "gstin": gstin.gstin}


@app.post("/api/gstins/{gstin_id}/periods", status_code=201)
def add_period(gstin_id: str, body: dict, user: User = Depends(require_write), db: Session = Depends(get_db)):
    gstin = owned(db, Gstin, gstin_id, user.firm_id)
    period = Period(id=new_id(), firm_id=user.firm_id, client_id=gstin.client_id,
                    gstin_id=gstin_id, fp=body["fp"])
    db.add(period)
    db.commit()
    return {"id": period.id, "fp": period.fp}


# ---------- uploads and matching ----------

@app.post("/api/periods/{period_id}/uploads", status_code=201)
async def upload_file(
    period_id: str,
    kind: str = Query(pattern="^(2b|books)$"),
    file: UploadFile = File(...),
    user: User = Depends(require_write),
    db: Session = Depends(get_db),
):
    owned(db, Period, period_id, user.firm_id)
    content = await file.read()
    checksum = hashlib.sha256(content).hexdigest()
    with tempfile.NamedTemporaryFile(suffix=Path(file.filename or "upload").suffix, delete=False) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)
    try:
        records = parse_gstr2b(tmp_path) if kind == "2b" else parse_purchase_register(tmp_path)
    finally:
        tmp_path.unlink(missing_ok=True)

    upload = Upload(
        id=new_id(), firm_id=user.firm_id, period_id=period_id, kind=kind,
        filename=file.filename or "upload", checksum=checksum,
        uploaded_by=user.username, content=content,
    )
    db.add(upload)
    for record in records:
        db.add(Invoice(
            id=new_id(), firm_id=user.firm_id, period_id=period_id, upload_id=upload.id,
            source=record.source, source_row=record.source_row,
            supplier_gstin=record.supplier_gstin, supplier_name=record.supplier_name,
            invoice_number=record.invoice_number,
            invoice_number_normalised=record.invoice_number_normalised,
            invoice_date=record.invoice_date.isoformat(),
            taxable_value=float(record.taxable_value), igst=float(record.igst),
            cgst=float(record.cgst), sgst=float(record.sgst), cess=float(record.cess),
            document_type=record.document_type, table_name=record.table,
            itc_available=record.itc_available,
        ))
    db.commit()
    return {"upload_id": upload.id, "records": len(records), "checksum": checksum}


def _to_record(invoice: Invoice) -> InvoiceRecord:
    return InvoiceRecord(
        supplier_gstin=invoice.supplier_gstin, supplier_name=invoice.supplier_name,
        invoice_number=invoice.invoice_number,
        invoice_number_normalised=invoice.invoice_number_normalised,
        invoice_date=date.fromisoformat(invoice.invoice_date),
        taxable_value=Decimal(str(invoice.taxable_value)),
        igst=Decimal(str(invoice.igst)), cgst=Decimal(str(invoice.cgst)),
        sgst=Decimal(str(invoice.sgst)), cess=Decimal(str(invoice.cess)),
        document_type=invoice.document_type, period="", source=invoice.source,
        source_file="", source_row=invoice.source_row, table=invoice.table_name,
        itc_available=invoice.itc_available,
    )


@app.post("/api/periods/{period_id}/match-runs", status_code=201)
def create_match_run(period_id: str, user: User = Depends(require_write), db: Session = Depends(get_db)):
    owned(db, Period, period_id, user.firm_id)
    invoices = db.scalars(select(Invoice).where(Invoice.firm_id == user.firm_id, Invoice.period_id == period_id)).all()
    rows = {i.source_row: i.id for i in invoices}
    result = match([_to_record(i) for i in invoices if i.source == "2B"],
                   [_to_record(i) for i in invoices if i.source == "books"])

    run = MatchRun(id=new_id(), firm_id=user.firm_id, period_id=period_id,
                   created_by=user.username, document_count=len(invoices))
    db.add(run)
    for decision in result.decisions:
        pair = MatchPair(
            id=new_id(), firm_id=user.firm_id, run_id=run.id,
            two_b_invoice_id=rows.get(decision.two_b_row),
            books_invoice_ids=[rows[r] for r in decision.books_rows if r in rows],
            bucket=decision.bucket, tier=decision.tier, score=decision.score,
            reason_codes=list(decision.reason_codes), reason=decision.reason,
            confidence=decision.confidence,
        )
        db.add(pair)
        if decision.bucket != "matched":
            db.add(MismatchItem(id=new_id(), firm_id=user.firm_id, period_id=period_id,
                                run_id=run.id, pair_id=pair.id, bucket=decision.bucket, status="open"))
    for row in result.books_only + result.two_b_only:
        bucket = "books_only" if row in result.books_only else "2b_only"
        db.add(MismatchItem(id=new_id(), firm_id=user.firm_id, period_id=period_id,
                            run_id=run.id, bucket=bucket, status="open"))
    db.commit()
    return {"run_id": run.id, "decisions": len(result.decisions),
            "review_queue": len(result.review_queue), "items": (
                db.query(MismatchItem).filter(MismatchItem.run_id == run.id).count())}


# ---------- mismatch items and audit log ----------

@app.get("/api/periods/{period_id}/items")
def list_items(period_id: str, bucket: str | None = None,
               user: User = Depends(current_user), db: Session = Depends(get_db)):
    owned(db, Period, period_id, user.firm_id)
    query = select(MismatchItem).where(MismatchItem.firm_id == user.firm_id, MismatchItem.period_id == period_id)
    if bucket:
        query = query.where(MismatchItem.bucket == bucket)
    rows = db.scalars(query).all()
    return [{"id": i.id, "bucket": i.bucket, "owner": i.owner, "status": i.status,
             "due_date": i.due_date, "notes": i.notes} for i in rows]


@app.get("/api/periods/{period_id}/pairs")
def list_pairs(period_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    owned(db, Period, period_id, user.firm_id)
    query = select(MatchPair).join(MatchRun).where(
        MatchPair.firm_id == user.firm_id, MatchRun.period_id == period_id)
    return [{"id": p.id, "bucket": p.bucket, "tier": p.tier, "score": p.score,
             "reason_codes": p.reason_codes, "reason": p.reason, "confidence": p.confidence}
            for p in db.scalars(query).all()]


@app.patch("/api/items/{item_id}")
def update_item(item_id: str, body: dict, user: User = Depends(require_write), db: Session = Depends(get_db)):
    item = owned(db, MismatchItem, item_id, user.firm_id)
    changed = []
    for field in ("owner", "status", "notes", "due_date"):
        if field in body:
            setattr(item, field, body[field])
            changed.append(field)
    db.add(ItemEvent(id=new_id(), firm_id=user.firm_id, item_id=item.id,
                     actor=user.username, action="update", detail={"fields": sorted(changed)}))
    db.commit()
    return {"id": item.id, "status": item.status, "owner": item.owner}


@app.get("/api/items/{item_id}/events")
def item_events(item_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = owned(db, MismatchItem, item_id, user.firm_id)
    rows = db.scalars(select(ItemEvent).where(ItemEvent.firm_id == user.firm_id,
                                              ItemEvent.item_id == item.id)).all()
    return [{"id": e.id, "actor": e.actor, "action": e.action,
             "detail": e.detail, "created_at": e.created_at.isoformat()} for e in rows]


# ---------- pre-filing check, export, deletion ----------

@app.post("/api/periods/{period_id}/claims/check")
def check_claim(period_id: str, body: dict, user: User = Depends(require_write), db: Session = Depends(get_db)):
    owned(db, Period, period_id, user.firm_id)
    planned = Decimal(str(body["planned_credit"]))
    invoices = db.scalars(select(Invoice).where(
        Invoice.firm_id == user.firm_id, Invoice.period_id == period_id, Invoice.source == "2B")).all()
    safe = sum((Decimal(str(i.igst)) + Decimal(str(i.cgst)) + Decimal(str(i.sgst)) + Decimal(str(i.cess))
                for i in invoices if i.itc_available != "N"), Decimal(0))
    warning = "Planned credit exceeds the amount supported by GSTR-2B" if planned > safe else ""
    claim = Claim(id=new_id(), firm_id=user.firm_id, period_id=period_id,
                  planned_credit=float(planned), safe_amount=float(safe),
                  warning=warning, created_by=user.username)
    db.add(claim)
    db.commit()
    return {"planned_credit": float(planned), "safe_amount": float(safe), "warning": warning}


@app.get("/api/periods/{period_id}/export")
def export_items(period_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    owned(db, Period, period_id, user.firm_id)
    rows = db.scalars(select(MismatchItem).where(MismatchItem.firm_id == user.firm_id,
                                                MismatchItem.period_id == period_id)).all()
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["id", "bucket", "owner", "status", "due_date", "notes"])
    for item in rows:
        writer.writerow([item.id, item.bucket, item.owner or "", item.status,
                         item.due_date or "", item.notes or ""])
    return Response(content=out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=items.csv"})


@app.delete("/api/clients/{client_id}", status_code=204)
def delete_client(client_id: str, user: User = Depends(require_write), db: Session = Depends(get_db)):
    client = owned(db, Client, client_id, user.firm_id)
    period_ids = [p.id for p in db.scalars(select(Period).where(
        Period.firm_id == user.firm_id, Period.client_id == client.id)).all()]
    run_ids = [r.id for r in db.scalars(select(MatchRun).where(
        MatchRun.firm_id == user.firm_id, MatchRun.period_id.in_(period_ids))).all()] if period_ids else []
    item_ids = [i.id for i in db.scalars(select(MismatchItem).where(
        MismatchItem.firm_id == user.firm_id, MismatchItem.run_id.in_(run_ids))).all()] if run_ids else []
    if item_ids:
        db.execute(delete(ItemEvent).where(ItemEvent.item_id.in_(item_ids)))
        db.execute(delete(MismatchItem).where(MismatchItem.id.in_(item_ids)))
    if run_ids:
        db.execute(delete(MatchPair).where(MatchPair.run_id.in_(run_ids)))
        db.execute(delete(MatchRun).where(MatchRun.id.in_(run_ids)))
    if period_ids:
        for table in (Claim, Invoice, Upload):
            db.execute(delete(table).where(table.firm_id == user.firm_id,
                                           table.period_id.in_(period_ids)))
        db.execute(delete(Period).where(Period.firm_id == user.firm_id,
                                        Period.client_id == client.id))
    db.execute(delete(Gstin).where(Gstin.firm_id == user.firm_id, Gstin.client_id == client.id))
    db.delete(client)
    db.commit()
    return Response(status_code=204)
