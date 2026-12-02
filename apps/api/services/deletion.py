"""Deletion cascade. Deleting a client removes its files and records."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID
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
    Supplier3bStatus,
    Upload,
)


def delete_client(db: Session, client: Client) -> None:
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
