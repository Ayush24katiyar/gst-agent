"""Phase 3 workspace tests: no-auth single-tenant mode, audit log, pre-filing check."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from apps.api.db import LOCAL_FIRM_ID, Base, get_db
from apps.api.main import app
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
)

SYNTHETIC = Path(__file__).parents[1] / "synthetic"

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base.metadata.create_all(engine)
app.dependency_overrides[get_db] = lambda: TestingSession()
client = TestClient(app)

GSTIN_RE = re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b")


def make_period(gstin: str = "27ZZZZZ0001Z1Z0", fp: str = "112025") -> tuple[str, str, str]:
    c = client.post("/api/clients", json={"name": "Test client"}).json()
    g = client.post(f"/api/clients/{c['id']}/gstins", json={"gstin": gstin}).json()
    p = client.post(f"/api/gstins/{g['id']}/periods", json={"fp": fp}).json()
    return c["id"], g["id"], p["id"]


def upload_fixtures(period_id: str) -> None:
    for kind, name in (("2b", "sample_2b.json"), ("books", "sample_purchase_register.csv")):
        with (SYNTHETIC / name).open("rb") as fh:
            response = client.post(
                f"/api/periods/{period_id}/uploads?kind={kind}", files={"file": (name, fh)}
            )
        assert response.status_code == 201, response.text


@pytest.fixture(scope="module")
def workspace():
    client_id, gstin_id, period_id = make_period()
    upload_fixtures(period_id)
    run = client.post(f"/api/periods/{period_id}/match-runs")
    assert run.status_code == 201, run.text
    return {"client_id": client_id, "gstin_id": gstin_id,
            "period_id": period_id, "run": run.json()}


def test_no_login_required(workspace):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/api/clients").status_code == 200
    assert client.get(f"/api/periods/{workspace['period_id']}/items").status_code == 200


def test_every_row_is_tagged_with_the_local_firm(workspace):
    with TestingSession() as db:
        for model in (Client, Gstin, Period, Upload, Invoice, MatchRun,
                      MatchPair, MismatchItem, ItemEvent, Claim):
            rows = db.scalars(select(model)).all()
            assert all(row.firm_id == LOCAL_FIRM_ID for row in rows), model.__name__


def test_end_to_end_upload_match_resolve_export(workspace):
    period_id = workspace["period_id"]
    assert workspace["run"]["decisions"] == 15
    items = client.get(f"/api/periods/{period_id}/items").json()
    assert len(items) == 8  # six matched-with-differences + books_only + 2b_only
    item = items[0]
    patched = client.patch(f"/api/items/{item['id']}",
                           json={"status": "chased", "owner": "Supplier contact", "notes": "called"})
    assert patched.status_code == 200
    events = client.get(f"/api/items/{item['id']}/events").json()
    assert events[0]["action"] == "update"
    assert events[0]["detail"] == {"fields": ["notes", "owner", "status"]}
    exported = client.get(f"/api/periods/{period_id}/export")
    assert exported.status_code == 200 and "bucket" in exported.text
    pairs = client.get(f"/api/periods/{period_id}/pairs").json()
    assert len(pairs) == 15
    assert all(p["reason"] for p in pairs)


def test_audit_log_is_append_only(workspace):
    item_id = client.get(f"/api/periods/{workspace['period_id']}/items").json()[0]["id"]
    event_id = client.get(f"/api/items/{item_id}/events").json()[0]["id"]
    assert client.patch(f"/api/events/{event_id}", json={"action": "x"}).status_code == 404
    assert client.delete(f"/api/events/{event_id}").status_code == 404


def test_pre_filing_arithmetic_is_hand_computed():
    _, _, period_id = make_period()
    with TestingSession() as db:
        db.add_all([
            Invoice(id="claim-a", firm_id=LOCAL_FIRM_ID, period_id=period_id, upload_id="x", source="2B",
                    source_row=1, supplier_gstin="", invoice_number="A", invoice_number_normalised="A",
                    invoice_date="2025-11-01", taxable_value=1000, igst=100, cgst=0, sgst=0, cess=0,
                    document_type="invoice", itc_available="Y"),
            Invoice(id="claim-b", firm_id=LOCAL_FIRM_ID, period_id=period_id, upload_id="x", source="2B",
                    source_row=2, supplier_gstin="", invoice_number="B", invoice_number_normalised="B",
                    invoice_date="2025-11-02", taxable_value=500, igst=0, cgst=25, sgst=25, cess=0,
                    document_type="invoice", itc_available="Y"),
        ])
        db.commit()
    too_high = client.post(f"/api/periods/{period_id}/claims/check",
                           json={"planned_credit": 200}).json()
    assert too_high["safe_amount"] == 150.0
    assert too_high["warning"]
    safe = client.post(f"/api/periods/{period_id}/claims/check",
                       json={"planned_credit": 100}).json()
    assert safe["warning"] == ""


def test_no_client_values_in_logs(caplog, workspace):
    with caplog.at_level("DEBUG"):
        client.get(f"/api/periods/{workspace['period_id']}/items")
    assert not GSTIN_RE.search(caplog.text)


def test_delete_client_removes_its_data():
    client_id, _, period_id = make_period()
    upload_fixtures(period_id)
    client.post(f"/api/periods/{period_id}/match-runs")
    assert client.delete(f"/api/clients/{client_id}").status_code == 204
    with TestingSession() as db:
        c = db.get(Client, client_id)
        assert c is None
        assert db.scalar(select(func.count()).select_from(Period).where(Period.client_id == client_id)) == 0
