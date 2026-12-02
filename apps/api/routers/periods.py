from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID, get_db
from apps.api.deps import owned
from apps.api.models import (
    Claim,
    Client,
    Gstin,
    Invoice,
    MatchPair,
    MatchRun,
    MismatchItem,
    Period,
    Upload,
)
from apps.api.services.serializers import period_invoices, safe_amount

router = APIRouter(prefix="/api", tags=["periods"])


@router.get("/periods/{period_id}")
def period_detail(period_id: str, db: Session = Depends(get_db)):
    period = owned(db, Period, period_id)
    client = db.get(Client, period.client_id)
    gstin = db.get(Gstin, period.gstin_id)
    return {
        "id": period.id, "fp": period.fp,
        "client_id": period.client_id, "client_name": client.name if client else "",
        "gstin_id": period.gstin_id, "gstin": gstin.gstin if gstin else "",
    }


@router.get("/periods/{period_id}/summary")
def period_summary(period_id: str, db: Session = Depends(get_db)):
    period = owned(db, Period, period_id)
    client = db.get(Client, period.client_id)
    gstin = db.get(Gstin, period.gstin_id)
    invoices = list(period_invoices(db, period_id).values())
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
            "safe_amount": safe_amount(invoices),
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
