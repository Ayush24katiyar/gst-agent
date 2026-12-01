"""Shared API dependencies and constants."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID, get_db

__all__ = ["LOCAL_FIRM_ID", "LOCAL_USER", "get_db", "owned"]

LOCAL_USER = "local"


def owned(db: Session, model, object_id: str):
    """404 unless the object exists in the current tenant."""
    obj = db.get(model, object_id)
    if obj is None or obj.firm_id != LOCAL_FIRM_ID:
        raise HTTPException(status_code=404, detail="Not found")
    return obj
