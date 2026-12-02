from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.db import LOCAL_FIRM_ID, get_db
from apps.api.deps import owned
from apps.api.models import Client, Gstin, Period, new_id
from apps.api.services.deletion import delete_client

router = APIRouter(prefix="/api", tags=["clients"])


@router.post("/clients", status_code=201)
def create_client(body: dict, db: Session = Depends(get_db)):
    client = Client(id=new_id(), firm_id=LOCAL_FIRM_ID, name=body["name"])
    db.add(client)
    db.commit()
    return {"id": client.id, "name": client.name}


@router.get("/clients")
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


@router.get("/clients/{client_id}/gstins")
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


@router.post("/clients/{client_id}/gstins", status_code=201)
def add_gstin(client_id: str, body: dict, db: Session = Depends(get_db)):
    owned(db, Client, client_id)
    gstin = Gstin(id=new_id(), firm_id=LOCAL_FIRM_ID, client_id=client_id, gstin=body["gstin"])
    db.add(gstin)
    db.commit()
    return {"id": gstin.id, "gstin": gstin.gstin}


@router.post("/gstins/{gstin_id}/periods", status_code=201)
def add_period(gstin_id: str, body: dict, db: Session = Depends(get_db)):
    gstin = owned(db, Gstin, gstin_id)
    period = Period(id=new_id(), firm_id=LOCAL_FIRM_ID, client_id=gstin.client_id,
                    gstin_id=gstin_id, fp=body["fp"])
    db.add(period)
    db.commit()
    return {"id": period.id, "fp": period.fp}


@router.get("/gstins/{gstin_id}/periods")
def gstin_periods(gstin_id: str, db: Session = Depends(get_db)):
    gstin = owned(db, Gstin, gstin_id)
    rows = db.scalars(select(Period).where(
        Period.firm_id == LOCAL_FIRM_ID, Period.gstin_id == gstin_id)).all()
    return [{"id": p.id, "fp": p.fp, "client_id": gstin.client_id} for p in rows]


@router.delete("/clients/{client_id}", status_code=204)
def remove_client(client_id: str, db: Session = Depends(get_db)):
    client = owned(db, Client, client_id)
    delete_client(db, client)
    return Response(status_code=204)
