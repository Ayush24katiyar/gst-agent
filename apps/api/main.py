"""FastAPI resolution workspace (Phase 3).

Authentication is intentionally deferred: there is no login yet. The API runs in a
single-tenant mode using LOCAL_FIRM_ID, and every query still filters on firm_id so
that login/logout and real tenant switching can be added later without a rewrite.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import tempfile
from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from recon_core.errors import ReconError
from recon_core.ims_actions import ImsActionPlan, suggest_ims_actions
from recon_core.ims_export import build_action_json, write_actions_csv
from recon_core.matcher import match
from recon_core.models import InvoiceRecord
from recon_core.parsers import (
    parse_gstr2b,
    parse_ims,
    parse_purchase_register,
    parse_supplier_3b_status,
)
from recon_core.rule37a import Supplier3bStatus as Core3bStatus
from recon_core.rule37a import build_rule37a_plan
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID, Base, SessionLocal, engine, get_db
from apps.api.models import (
    Claim,
    Client,
    Firm,
    Gstin,
    Invoice,
    ItemEvent,
    MatchPair,
    MatchRun,
    MismatchItem,
    Period,
    Supplier3bStatus,
    Upload,
    new_id,
)

LOCAL_USER = "local"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.get(Firm, LOCAL_FIRM_ID) is None:
            db.add(Firm(id=LOCAL_FIRM_ID, name="Local (single tenant)"))
            db.commit()
    yield


app = FastAPI(title="GST ITC Resolution Workspace", lifespan=lifespan)

# The Vite dev server runs on :5173; allow it so the UI can call the API directly
# as well as through the Vite proxy.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def owned(db: Session, model, object_id: str):
    obj = db.get(model, object_id)
    if obj is None or obj.firm_id != LOCAL_FIRM_ID:
        raise HTTPException(status_code=404, detail="Not found")
    return obj


# ---------- serialisation helpers ----------

def _invoice_json(i: Invoice) -> dict:
    return {
        "id": i.id, "source": i.source, "source_row": i.source_row,
        "supplier_gstin": i.supplier_gstin, "supplier_name": i.supplier_name,
        "invoice_number": i.invoice_number,
        "invoice_number_normalised": i.invoice_number_normalised,
        "invoice_date": i.invoice_date,
        "taxable_value": float(i.taxable_value), "igst": float(i.igst),
        "cgst": float(i.cgst), "sgst": float(i.sgst), "cess": float(i.cess),
        "document_type": i.document_type, "table_name": i.table_name,
        "itc_available": i.itc_available, "ims_action": i.ims_action,
    }


def _pair_json(p: MatchPair, invoices: dict[str, Invoice]) -> dict:
    two_b = invoices.get(p.two_b_invoice_id) if p.two_b_invoice_id else None
    books = [invoices[i] for i in (p.books_invoice_ids or []) if i in invoices]
    return {
        "id": p.id, "bucket": p.bucket, "tier": p.tier, "score": p.score,
        "reason_codes": p.reason_codes, "reason": p.reason, "confidence": p.confidence,
        "two_b": _invoice_json(two_b) if two_b else None,
        "books": [_invoice_json(b) for b in books],
    }


def _item_json(item: MismatchItem, pairs: dict[str, MatchPair],
               invoices: dict[str, Invoice]) -> dict:
    pair = pairs.get(item.pair_id) if item.pair_id else None
    two_b = invoices.get(item.two_b_invoice_id) if item.two_b_invoice_id else None
    books = [invoices[i] for i in (item.books_invoice_ids or []) if i in invoices]
    return {
        "id": item.id, "bucket": item.bucket, "status": item.status,
        "owner": item.owner, "due_date": item.due_date, "notes": item.notes,
        "created_at": item.created_at.isoformat(),
        "pair": _pair_json(pair, invoices) if pair else None,
        "two_b": _invoice_json(two_b) if two_b else None,
        "books": [_invoice_json(b) for b in books],
    }


def _period_invoices(db: Session, period_id: str) -> dict[str, Invoice]:
    rows = db.scalars(select(Invoice).where(
        Invoice.firm_id == LOCAL_FIRM_ID, Invoice.period_id == period_id)).all()
    return {i.id: i for i in rows}


def _period_pairs(db: Session, period_id: str) -> dict[str, MatchPair]:
    rows = db.scalars(select(MatchPair).join(MatchRun).where(
        MatchPair.firm_id == LOCAL_FIRM_ID, MatchRun.period_id == period_id)).all()
    return {p.id: p for p in rows}


def _safe_amount(invoices: list[Invoice]) -> float:
    """ITC supported by 2B: every 2B row whose itc_available is not 'N'."""
    total = sum((Decimal(str(i.igst)) + Decimal(str(i.cgst)) + Decimal(str(i.sgst))
                 + Decimal(str(i.cess))
                 for i in invoices if i.source == "2B" and i.itc_available != "N"),
                Decimal(0))
    return float(total)



# ---------- firm/client/period structure ----------

@app.post("/api/clients", status_code=201)
def create_client(body: dict, db: Session = Depends(get_db)):
    client = Client(id=new_id(), firm_id=LOCAL_FIRM_ID, name=body["name"])
    db.add(client)
    db.commit()
    return {"id": client.id, "name": client.name}


@app.get("/api/clients")
def list_clients(db: Session = Depends(get_db)):
    rows = db.scalars(select(Client).where(Client.firm_id == LOCAL_FIRM_ID)).all()
    result = []
    for c in rows:
        gstins = db.scalars(select(Gstin).where(
            Gstin.firm_id == LOCAL_FIRM_ID, Gstin.client_id == c.id)).all()
        period_count = sum(len(db.scalars(select(Period).where(
            Period.firm_id == LOCAL_FIRM_ID, Period.gstin_id == g.id)).all()) for g in gstins)
        result.append({"id": c.id, "name": c.name,
                       "gstin_count": len(gstins), "period_count": period_count})
    return result


@app.get("/api/clients/{client_id}/gstins")
def client_gstins(client_id: str, db: Session = Depends(get_db)):
    owned(db, Client, client_id)
    gstins = db.scalars(select(Gstin).where(
        Gstin.firm_id == LOCAL_FIRM_ID, Gstin.client_id == client_id)).all()
    result = []
    for g in gstins:
        periods = db.scalars(select(Period).where(
            Period.firm_id == LOCAL_FIRM_ID, Period.gstin_id == g.id)).all()
        result.append({"id": g.id, "gstin": g.gstin,
                       "periods": [{"id": p.id, "fp": p.fp} for p in periods]})
    return result


@app.post("/api/clients/{client_id}/gstins", status_code=201)
def add_gstin(client_id: str, body: dict, db: Session = Depends(get_db)):
    owned(db, Client, client_id)
    gstin = Gstin(id=new_id(), firm_id=LOCAL_FIRM_ID, client_id=client_id, gstin=body["gstin"])
    db.add(gstin)
    db.commit()
    return {"id": gstin.id, "gstin": gstin.gstin}


@app.get("/api/gstins/{gstin_id}/periods")
def gstin_periods(gstin_id: str, db: Session = Depends(get_db)):
    gstin = owned(db, Gstin, gstin_id)
    rows = db.scalars(select(Period).where(
        Period.firm_id == LOCAL_FIRM_ID, Period.gstin_id == gstin_id)).all()
    return [{"id": p.id, "fp": p.fp, "client_id": gstin.client_id} for p in rows]


@app.post("/api/gstins/{gstin_id}/periods", status_code=201)
def add_period(gstin_id: str, body: dict, db: Session = Depends(get_db)):
    gstin = owned(db, Gstin, gstin_id)
    period = Period(id=new_id(), firm_id=LOCAL_FIRM_ID, client_id=gstin.client_id,
                    gstin_id=gstin_id, fp=body["fp"])
    db.add(period)
    db.commit()
    return {"id": period.id, "fp": period.fp}


@app.get("/api/periods/{period_id}")
def period_detail(period_id: str, db: Session = Depends(get_db)):
    period = owned(db, Period, period_id)
    client = db.get(Client, period.client_id)
    gstin = db.get(Gstin, period.gstin_id)
    return {
        "id": period.id, "fp": period.fp,
        "client_id": period.client_id, "client_name": client.name if client else "",
        "gstin_id": period.gstin_id, "gstin": gstin.gstin if gstin else "",
    }



# ---------- uploads and matching ----------

@app.post("/api/periods/{period_id}/uploads", status_code=201)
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
        itc_available=invoice.itc_available, ims_action=invoice.ims_action,
    )


@app.post("/api/periods/{period_id}/match-runs", status_code=201)
def create_match_run(period_id: str, db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    invoices = db.scalars(select(Invoice).where(
        Invoice.firm_id == LOCAL_FIRM_ID, Invoice.period_id == period_id)).all()
    # source_row is only unique within one source, so keep a separate map per side.
    two_b_rows = {i.source_row: i.id for i in invoices if i.source == "2B"}
    books_rows = {i.source_row: i.id for i in invoices if i.source == "books"}
    result = match([_to_record(i) for i in invoices if i.source == "2B"],
                   [_to_record(i) for i in invoices if i.source == "books"])

    run = MatchRun(id=new_id(), firm_id=LOCAL_FIRM_ID, period_id=period_id,
                   created_by=LOCAL_USER, document_count=len(invoices))
    db.add(run)
    for decision in result.decisions:
        pair = MatchPair(
            id=new_id(), firm_id=LOCAL_FIRM_ID, run_id=run.id,
            two_b_invoice_id=two_b_rows.get(decision.two_b_row),
            books_invoice_ids=[books_rows[r] for r in decision.books_rows if r in books_rows],
            bucket=decision.bucket, tier=decision.tier, score=decision.score,
            reason_codes=list(decision.reason_codes), reason=decision.reason,
            confidence=decision.confidence,
        )
        db.add(pair)
        if decision.bucket != "matched":
            db.add(MismatchItem(id=new_id(), firm_id=LOCAL_FIRM_ID, period_id=period_id,
                                run_id=run.id, pair_id=pair.id, bucket=decision.bucket, status="open",
                                two_b_invoice_id=two_b_rows.get(decision.two_b_row),
                                books_invoice_ids=[books_rows[r] for r in decision.books_rows if r in books_rows]))
    for row in result.books_only:
        db.add(MismatchItem(id=new_id(), firm_id=LOCAL_FIRM_ID, period_id=period_id,
                            run_id=run.id, bucket="books_only", status="open",
                            two_b_invoice_id=None, books_invoice_ids=[books_rows[row]]))
    for row in result.two_b_only:
        db.add(MismatchItem(id=new_id(), firm_id=LOCAL_FIRM_ID, period_id=period_id,
                            run_id=run.id, bucket="2b_only", status="open",
                            two_b_invoice_id=two_b_rows[row], books_invoice_ids=[]))
    db.commit()
    return {"run_id": run.id, "decisions": len(result.decisions),
            "review_queue": len(result.review_queue), "items": (
                db.query(MismatchItem).filter(MismatchItem.run_id == run.id).count())}


# ---------- IMS workflow (pre-2B actions) ----------

def _compute_ims_plan(
    db: Session, period: Period
) -> tuple[ImsActionPlan, dict[int, InvoiceRecord]]:
    """Suggest IMS actions from the latest IMS upload and the books."""
    invoices = db.scalars(select(Invoice).where(
        Invoice.firm_id == LOCAL_FIRM_ID, Invoice.period_id == period.id)).all()
    ims_invoices = [i for i in invoices if i.source == "ims"]
    if not ims_invoices:
        raise HTTPException(status_code=422,
                            detail="Upload the IMS download first (kind=ims)")
    ims_records = [_to_record(i) for i in ims_invoices]
    books_records = [_to_record(i) for i in invoices if i.source == "books"]
    # _to_record leaves period empty; the suggester needs it for follow-up
    # messages, so patch it from the period row before computing.
    for record in ims_records + books_records:
        record.period = period.fp
    plan = suggest_ims_actions(ims_records, books_records)
    records = {r.source_row: r for r in ims_records}
    return plan, records


@app.post("/api/periods/{period_id}/ims/actions")
def ims_actions(period_id: str, db: Session = Depends(get_db)):
    period = owned(db, Period, period_id)
    plan, _ = _compute_ims_plan(db, period)
    invoices = _period_invoices(db, period_id)
    ims_rows = {i.source_row: i.id for i in invoices.values() if i.source == "ims"}
    books_rows = {i.source_row: i.id for i in invoices.values() if i.source == "books"}
    actions = []
    for a in plan.actions:
        actions.append({
            "ims_row": a.ims_row, "action": a.action,
            "existing_action": a.existing_action, "changed": a.changed,
            "needs_review": a.needs_review, "confidence": a.confidence,
            "reason_codes": list(a.reason_codes), "reason": a.reason,
            "ims": _invoice_json(invoices[ims_rows[a.ims_row]]),
            "books": [_invoice_json(invoices[books_rows[r]])
                      for r in a.books_rows if r in books_rows],
        })
    follow_ups = []
    for f in plan.follow_ups:
        follow_ups.append({
            "books_row": f.books_row, "reason_codes": list(f.reason_codes),
            "reason": f.reason, "message": f.message,
            "books": _invoice_json(invoices[books_rows[f.books_row]]),
        })
    return {"period_id": period_id, "summary": plan.summary,
            "actions": actions, "follow_ups": follow_ups}


@app.get("/api/periods/{period_id}/ims/actions/export")
def ims_actions_export(
    period_id: str,
    format: str = Query(default="csv", pattern="^(csv|json)$"),
    db: Session = Depends(get_db),
):
    period = owned(db, Period, period_id)
    plan, records = _compute_ims_plan(db, period)
    if format == "json":
        gstin = db.get(Gstin, period.gstin_id)
        payload = build_action_json(plan, records, gstin.gstin if gstin else "", period.fp)
        content = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        return Response(content=content, media_type="application/json",
                        headers={"Content-Disposition":
                                 "attachment; filename=ims_actions.json"})
    out = io.StringIO()
    write_actions_csv(plan, records, out)
    return Response(content=out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition":
                             "attachment; filename=ims_actions.csv"})


# ---------- Rule 37A tracker ----------

def _record_json(record: InvoiceRecord) -> dict:
    return {
        "supplier_gstin": record.supplier_gstin, "supplier_name": record.supplier_name,
        "invoice_number": record.invoice_number,
        "invoice_date": record.invoice_date.isoformat(),
        "taxable_value": float(record.taxable_value), "igst": float(record.igst),
        "cgst": float(record.cgst), "sgst": float(record.sgst),
        "cess": float(record.cess), "document_type": record.document_type,
        "period": record.period,
    }


def _rule37a_plan(db: Session, gstin: Gstin):
    periods = db.scalars(select(Period).where(
        Period.firm_id == LOCAL_FIRM_ID, Period.gstin_id == gstin.id)).all()
    fp_by_period = {p.id: p.fp for p in periods}
    invoices = (
        db.scalars(select(Invoice).where(
            Invoice.firm_id == LOCAL_FIRM_ID, Invoice.source == "books",
            Invoice.period_id.in_(fp_by_period.keys()))).all()
        if periods else []
    )
    records = []
    for i in invoices:
        record = _to_record(i)
        record.period = fp_by_period[i.period_id]
        records.append(record)

    status_rows = db.scalars(select(Supplier3bStatus).where(
        Supplier3bStatus.firm_id == LOCAL_FIRM_ID,
        Supplier3bStatus.gstin_id == gstin.id,
    ).order_by(Supplier3bStatus.created_at)).all()
    statuses = [
        Core3bStatus(
            supplier_gstin=s.supplier_gstin, supplier_name=s.supplier_name,
            fp=s.fp, status=s.status,
            filed_date=date.fromisoformat(s.filed_date) if s.filed_date else None,
        )
        for s in status_rows
    ]
    plan = build_rule37a_plan(records, statuses)
    return plan, len(status_rows)


@app.post("/api/gstins/{gstin_id}/rule37a/status", status_code=201)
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


@app.get("/api/gstins/{gstin_id}/rule37a")
def rule37a_tracker(gstin_id: str, db: Session = Depends(get_db)):
    gstin = owned(db, Gstin, gstin_id)
    plan, status_count = _rule37a_plan(db, gstin)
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
             "invoice": _record_json(r.invoice)}
            for r in plan.rows
        ],
    }


@app.get("/api/gstins/{gstin_id}/rule37a/export")
def export_rule37a(gstin_id: str, db: Session = Depends(get_db)):
    gstin = owned(db, Gstin, gstin_id)
    plan, _ = _rule37a_plan(db, gstin)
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


# ---------- mismatch items and audit log ----------

@app.get("/api/periods/{period_id}/items")
def list_items(period_id: str, bucket: str | None = None, run_id: str | None = None,
               db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    if run_id is None:
        latest = db.scalars(select(MatchRun).where(
            MatchRun.firm_id == LOCAL_FIRM_ID,
            MatchRun.period_id == period_id,
        ).order_by(MatchRun.created_at.desc())).first()
        run_id = latest.id if latest else ""
    query = select(MismatchItem).where(MismatchItem.firm_id == LOCAL_FIRM_ID,
                                       MismatchItem.period_id == period_id,
                                       MismatchItem.run_id == run_id)
    if bucket:
        query = query.where(MismatchItem.bucket == bucket)
    rows = db.scalars(query).all()
    invoices = _period_invoices(db, period_id)
    pairs = _period_pairs(db, period_id)
    return [_item_json(i, pairs, invoices) for i in rows]


@app.get("/api/items/{item_id}")
def item_detail(item_id: str, db: Session = Depends(get_db)):
    item = owned(db, MismatchItem, item_id)
    invoices = _period_invoices(db, item.period_id)
    pairs = _period_pairs(db, item.period_id)
    return _item_json(item, pairs, invoices)


@app.get("/api/periods/{period_id}/pairs")
def list_pairs(period_id: str, db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    query = select(MatchPair).join(MatchRun).where(
        MatchPair.firm_id == LOCAL_FIRM_ID, MatchRun.period_id == period_id)
    invoices = _period_invoices(db, period_id)
    return [_pair_json(p, invoices) for p in db.scalars(query).all()]


@app.patch("/api/items/{item_id}")
def update_item(item_id: str, body: dict, db: Session = Depends(get_db)):
    item = owned(db, MismatchItem, item_id)
    changed = []
    for field in ("owner", "status", "notes", "due_date"):
        if field not in body:
            continue
        new = body[field]
        old = getattr(item, field)
        # Empty string and NULL mean the same thing for the optional fields.
        if (old or None) == (new or None):
            continue
        setattr(item, field, new or None)
        changed.append(field)
    if changed:
        db.add(ItemEvent(id=new_id(), firm_id=LOCAL_FIRM_ID, item_id=item.id,
                         actor=LOCAL_USER, action="update", detail={"fields": sorted(changed)}))
    db.commit()
    return {"id": item.id, "status": item.status, "owner": item.owner}


@app.get("/api/items/{item_id}/events")
def item_events(item_id: str, db: Session = Depends(get_db)):
    item = owned(db, MismatchItem, item_id)
    rows = db.scalars(select(ItemEvent).where(ItemEvent.firm_id == LOCAL_FIRM_ID,
                                              ItemEvent.item_id == item.id)).all()
    return [{"id": e.id, "actor": e.actor, "action": e.action,
             "detail": e.detail, "created_at": e.created_at.isoformat()} for e in rows]


# ---------- dashboard ----------

@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db)):
    clients = db.scalars(select(Client).where(Client.firm_id == LOCAL_FIRM_ID)).all()
    periods = db.scalars(select(Period).where(Period.firm_id == LOCAL_FIRM_ID)).all()
    rows = []
    totals = {"clients": len(clients), "periods": len(periods),
              "open_items": 0, "safe_amount": 0.0}
    for p in periods:
        client = db.get(Client, p.client_id)
        gstin = db.get(Gstin, p.gstin_id)
        invoices = db.scalars(select(Invoice).where(
            Invoice.firm_id == LOCAL_FIRM_ID, Invoice.period_id == p.id)).all()
        items = db.scalars(select(MismatchItem).where(
            MismatchItem.firm_id == LOCAL_FIRM_ID, MismatchItem.period_id == p.id)).all()
        by_bucket: dict[str, int] = {}
        open_items = 0
        for i in items:
            by_bucket[i.bucket] = by_bucket.get(i.bucket, 0) + 1
            if i.status == "open":
                open_items += 1
        safe = _safe_amount(list(invoices))
        totals["open_items"] += open_items
        totals["safe_amount"] += safe
        rows.append({
            "id": p.id, "fp": p.fp,
            "client_id": p.client_id, "client_name": client.name if client else "",
            "gstin": gstin.gstin if gstin else "",
            "items": {"total": len(items), "open": open_items, "by_bucket": by_bucket},
            "invoices": {"2B": sum(1 for i in invoices if i.source == "2B"),
                         "books": sum(1 for i in invoices if i.source == "books"),
                         "ims": sum(1 for i in invoices if i.source == "ims")},
            "safe_amount": safe,
        })
    rows.sort(key=lambda r: (r["client_name"], r["fp"]), reverse=False)
    return {"totals": totals, "periods": rows}


# ---------- period summary ----------

@app.get("/api/periods/{period_id}/summary")
def period_summary(period_id: str, db: Session = Depends(get_db)):
    period = owned(db, Period, period_id)
    client = db.get(Client, period.client_id)
    gstin = db.get(Gstin, period.gstin_id)
    invoices = list(_period_invoices(db, period_id).values())
    uploads = db.scalars(select(Upload).where(
        Upload.firm_id == LOCAL_FIRM_ID, Upload.period_id == period_id)).all()
    upload_rows = []
    for u in uploads:
        count = db.scalar(select(func.count(Invoice.id)).where(Invoice.upload_id == u.id)) or 0
        upload_rows.append({"id": u.id, "kind": u.kind, "filename": u.filename,
                            "checksum": u.checksum, "uploaded_at": u.uploaded_at.isoformat(),
                            "records": count})

    runs = db.scalars(select(MatchRun).where(
        MatchRun.firm_id == LOCAL_FIRM_ID, MatchRun.period_id == period_id
    ).order_by(MatchRun.created_at.desc())).all()
    items = db.scalars(select(MismatchItem).where(
        MismatchItem.firm_id == LOCAL_FIRM_ID, MismatchItem.period_id == period_id)).all()
    by_bucket: dict[str, int] = {}
    by_status: dict[str, int] = {}
    for i in items:
        by_bucket[i.bucket] = by_bucket.get(i.bucket, 0) + 1
        by_status[i.status] = by_status.get(i.status, 0) + 1

    last_run = None
    if runs:
        run = runs[0]
        pair_rows = db.scalars(select(MatchPair).where(
            MatchPair.firm_id == LOCAL_FIRM_ID, MatchPair.run_id == run.id)).all()
        last_run = {
            "id": run.id, "created_at": run.created_at.isoformat(),
            "document_count": run.document_count, "decisions": len(pair_rows),
            "review_queue": sum(1 for p in pair_rows if p.confidence == "low"),
            "items": sum(1 for i in items if i.run_id == run.id),
        }

    claims = db.scalars(select(Claim).where(
        Claim.firm_id == LOCAL_FIRM_ID, Claim.period_id == period_id
    ).order_by(Claim.created_at.desc())).all()

    return {
        "period": {"id": period.id, "fp": period.fp,
                   "client_id": period.client_id, "client_name": client.name if client else "",
                   "gstin_id": period.gstin_id, "gstin": gstin.gstin if gstin else ""},
        "uploads": upload_rows,
        "invoices": {
            "2B": sum(1 for i in invoices if i.source == "2B"),
            "books": sum(1 for i in invoices if i.source == "books"),
            "ims": sum(1 for i in invoices if i.source == "ims"),
            "safe_amount": _safe_amount(invoices),
        },
        "items": {"total": len(items),
                  "open": sum(1 for i in items if i.status == "open"),
                  "by_bucket": by_bucket, "by_status": by_status},
        "runs": [{"id": r.id, "created_at": r.created_at.isoformat(),
                  "document_count": r.document_count} for r in runs],
        "last_run": last_run,
        "claims": [{"id": c.id, "planned_credit": float(c.planned_credit),
                    "safe_amount": float(c.safe_amount), "warning": c.warning,
                    "created_at": c.created_at.isoformat()} for c in claims],
    }


# ---------- pre-filing check, export, deletion ----------

@app.post("/api/periods/{period_id}/claims/check")
def check_claim(period_id: str, body: dict, db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    planned = Decimal(str(body["planned_credit"]))
    invoices = db.scalars(select(Invoice).where(
        Invoice.firm_id == LOCAL_FIRM_ID, Invoice.period_id == period_id,
        Invoice.source == "2B")).all()
    safe = sum((Decimal(str(i.igst)) + Decimal(str(i.cgst)) + Decimal(str(i.sgst)) + Decimal(str(i.cess))
                for i in invoices if i.itc_available != "N"), Decimal(0))
    warning = "Planned credit exceeds the amount supported by GSTR-2B" if planned > safe else ""
    claim = Claim(id=new_id(), firm_id=LOCAL_FIRM_ID, period_id=period_id,
                  planned_credit=float(planned), safe_amount=float(safe),
                  warning=warning, created_by=LOCAL_USER)
    db.add(claim)
    db.commit()
    return {"planned_credit": float(planned), "safe_amount": float(safe), "warning": warning}


@app.get("/api/periods/{period_id}/claims")
def period_claims(period_id: str, db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    rows = db.scalars(select(Claim).where(
        Claim.firm_id == LOCAL_FIRM_ID, Claim.period_id == period_id
    ).order_by(Claim.created_at.desc())).all()
    return [{"id": c.id, "planned_credit": float(c.planned_credit),
             "safe_amount": float(c.safe_amount), "warning": c.warning,
             "created_at": c.created_at.isoformat()} for c in rows]


@app.get("/api/periods/{period_id}/export")
def export_items(period_id: str, run_id: str | None = None,
                 db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    if run_id is None:
        latest = db.scalars(select(MatchRun).where(
            MatchRun.firm_id == LOCAL_FIRM_ID, MatchRun.period_id == period_id
        ).order_by(MatchRun.created_at.desc())).first()
        run_id = latest.id if latest else ""
    rows = db.scalars(select(MismatchItem).where(
        MismatchItem.firm_id == LOCAL_FIRM_ID, MismatchItem.period_id == period_id,
        MismatchItem.run_id == run_id)).all()
    invoices = _period_invoices(db, period_id)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["id", "bucket", "status", "owner", "due_date", "notes",
                     "supplier_gstin", "supplier_name", "invoice_number", "invoice_date",
                     "taxable_value", "igst", "cgst", "sgst", "cess"])
    for item in rows:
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
    return Response(content=out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=items.csv"})


@app.delete("/api/clients/{client_id}", status_code=204)
def delete_client(client_id: str, db: Session = Depends(get_db)):
    client = owned(db, Client, client_id)
    period_ids = [p.id for p in db.scalars(select(Period).where(
        Period.firm_id == LOCAL_FIRM_ID, Period.client_id == client.id)).all()]
    run_ids = [r.id for r in db.scalars(select(MatchRun).where(
        MatchRun.firm_id == LOCAL_FIRM_ID, MatchRun.period_id.in_(period_ids))).all()] if period_ids else []
    item_ids = [i.id for i in db.scalars(select(MismatchItem).where(
        MismatchItem.firm_id == LOCAL_FIRM_ID, MismatchItem.run_id.in_(run_ids))).all()] if run_ids else []
    if item_ids:
        db.execute(delete(ItemEvent).where(ItemEvent.item_id.in_(item_ids)))
        db.execute(delete(MismatchItem).where(MismatchItem.id.in_(item_ids)))
    if run_ids:
        db.execute(delete(MatchPair).where(MatchPair.run_id.in_(run_ids)))
        db.execute(delete(MatchRun).where(MatchRun.id.in_(run_ids)))
    if period_ids:
        for table in (Claim, Invoice, Upload):
            db.execute(delete(table).where(table.firm_id == LOCAL_FIRM_ID,
                                           table.period_id.in_(period_ids)))
        db.execute(delete(Period).where(Period.firm_id == LOCAL_FIRM_ID,
                                        Period.client_id == client.id))
    gstin_ids = [g.id for g in db.scalars(select(Gstin).where(
        Gstin.firm_id == LOCAL_FIRM_ID, Gstin.client_id == client.id)).all()]
    if gstin_ids:
        db.execute(delete(Supplier3bStatus).where(
            Supplier3bStatus.gstin_id.in_(gstin_ids)))
    db.execute(delete(Gstin).where(Gstin.firm_id == LOCAL_FIRM_ID,
                                   Gstin.client_id == client.id))
    db.delete(client)
    db.commit()
    return Response(status_code=204)
