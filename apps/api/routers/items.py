from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID, get_db
from apps.api.deps import LOCAL_USER, owned
from apps.api.models import ItemEvent, MatchPair, MatchRun, MismatchItem, Period, new_id
from apps.api.services.serializers import (
    item_json,
    pair_json,
    period_invoices,
    period_pairs,
)

router = APIRouter(prefix="/api", tags=["items"])


@router.get("/periods/{period_id}/items")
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
    invoices = period_invoices(db, period_id)
    pairs = period_pairs(db, period_id)
    return [item_json(i, pairs, invoices) for i in rows]


@router.get("/items/{item_id}")
def item_detail(item_id: str, db: Session = Depends(get_db)):
    item = owned(db, MismatchItem, item_id)
    invoices = period_invoices(db, item.period_id)
    pairs = period_pairs(db, item.period_id)
    return item_json(item, pairs, invoices)


@router.get("/periods/{period_id}/pairs")
def list_pairs(period_id: str, db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    query = select(MatchPair).join(MatchRun).where(
        MatchPair.firm_id == LOCAL_FIRM_ID, MatchRun.period_id == period_id)
    invoices = period_invoices(db, period_id)
    return [pair_json(p, invoices) for p in db.scalars(query).all()]


@router.patch("/items/{item_id}")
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
                         actor=LOCAL_USER, action="update",
                         detail={"fields": sorted(changed)}))
    db.commit()
    return {"id": item.id, "status": item.status, "owner": item.owner}


@router.get("/items/{item_id}/events")
def item_events(item_id: str, db: Session = Depends(get_db)):
    item = owned(db, MismatchItem, item_id)
    rows = db.scalars(select(ItemEvent).where(ItemEvent.firm_id == LOCAL_FIRM_ID,
                                              ItemEvent.item_id == item.id)).all()
    return [{"id": e.id, "actor": e.actor, "action": e.action,
             "detail": e.detail, "created_at": e.created_at.isoformat()} for e in rows]
