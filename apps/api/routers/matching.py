from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from apps.api.db import get_db
from apps.api.deps import LOCAL_USER, owned
from apps.api.models import Period
from apps.api.services.matching import run_matching

router = APIRouter(prefix="/api", tags=["matching"])


@router.post("/periods/{period_id}/match-runs", status_code=201)
def create_match_run(period_id: str, db: Session = Depends(get_db)):
    owned(db, Period, period_id)
    return run_matching(db, period_id, created_by=LOCAL_USER)
