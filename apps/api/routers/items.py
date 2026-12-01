from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID, get_db
from apps.api.deps import LOCAL_USER, owned
from apps.api.models import ItemEvent, MatchPair, MatchRun, MismatchItem, Period, new_id

router = APIRouter(prefix="/api", tags=["items"])


@router.get("/periods/{period_id}/items")
def list_items(period_id: str, bucket: str | None = None, db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    query = select(MismatchItem).where(MismatchItem.firm_id == LOCAL_FIRM_ID,
                                       MismatchItem.period_id == period_id)
    if bucket:
        query = query.where(MismatchItem.bucket == bucket)
    rows = db.scalars(query).all()
    return [{"id": i.id, "bucket": i.bucket, "owner": i.owner, "status": i.status,
             "due_date": i.due_date, "notes": i.notes} for i in rows]


@router.get("/periods/{period_id}/pairs")
def list_pairs(period_id: str, db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    query = select(MatchPair).join(MatchRun).where(
        MatchPair.firm_id == LOCAL_FIRM_ID, MatchRun.period_id == period_id)
    return [{"id": p.id, "bucket": p.bucket, "tier": p.tier, "score": p.score,
             "reason_codes": p.reason_codes, "reason": p.reason, "confidence": p.confidence}
            for p in db.scalars(query).all()]


@router.patch("/items/{item_id}")
def update_item(item_id: str, body: dict, db: Session = Depends(get_db)):
    item = owned(db, MismatchItem, item_id)
    changed = []
    for field in ("owner", "status", "notes", "due_date"):
        if field in body:
            setattr(item, field, body[field])
            changed.append(field)
    db.add(ItemEvent(id=new_id(), firm_id=LOCAL_FIRM_ID, item_id=item.id,
                     actor=LOCAL_USER, action="update", detail={"fields": sorted(changed)}))
    db.commit()
    return {"id": item.id, "status": item.status, "owner": item.owner}


@router.get("/items/{item_id}/events")
def item_events(item_id: str, db: Session = Depends(get_db)):
    item = owned(db, MismatchItem, item_id)
    rows = db.scalars(select(ItemEvent).where(ItemEvent.firm_id == LOCAL_FIRM_ID,
                                              ItemEvent.item_id == item.id)).all()
    return [{"id": e.id, "actor": e.actor, "action": e.action,
             "detail": e.detail, "created_at": e.created_at.isoformat()} for e in rows]
