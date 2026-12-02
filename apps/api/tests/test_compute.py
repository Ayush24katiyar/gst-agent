"""Contract tests for the stateless compute API."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from apps.api.main import app

SYNTHETIC = Path(__file__).resolve().parents[3] / "packages" / "recon_core" / "tests" / "synthetic"
PERIOD = "112025"


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def _parse(client: TestClient, kind: str, filename: str) -> list[dict]:
    path = SYNTHETIC / filename
    with path.open("rb") as fh:
        if kind == "status3b":
            response = client.post("/api/parse/status3b", files={"file": (filename, fh)})
        else:
            response = client.post(
                f"/api/parse/file?kind={kind}&expected_period={PERIOD}",
                files={"file": (filename, fh)},
            )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["count"] == len(body["records"])
    return body["records"]


@pytest.fixture(scope="module")
def records(client):
    two_b = _parse(client, "2b", "sample_2b.json")
    books = _parse(client, "books", "sample_purchase_register.csv")
    assert two_b and books
    assert all(r["period"] == PERIOD for r in two_b + books)
    return {"two_b": two_b, "books": books}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_parse_outputs_full_record_shape(records):
    record = records["two_b"][0]
    for field in (
        "supplier_gstin", "invoice_number", "invoice_number_normalised",
        "invoice_date", "taxable_value", "igst", "cgst", "sgst", "cess",
        "document_type", "source", "source_row", "period",
    ):
        assert field in record


def test_match_returns_decisions_and_items(client, records):
    response = client.post("/api/match", json=records)
    assert response.status_code == 200, response.text
    body = response.json()
    counts = body["counts"]
    assert counts["decisions"] > 0
    assert counts["items"] == len(body["items"])
    assert counts["review_queue"] <= counts["decisions"]
    assert all(d["reason"] for d in body["decisions"])
    assert all(item["bucket"] for item in body["items"])


def test_match_rejects_bad_records(client):
    response = client.post("/api/match", json={"two_b": [{"supplier_gstin": "x"}], "books": []})
    assert response.status_code == 422


def test_ims_plan(client, records):
    ims = _parse(client, "ims", "ims_sample.csv")
    body = {"gstin": "27ZZZZZ0001Z1Z0", "period_fp": PERIOD, "ims": ims, "books": records["books"]}
    response = client.post("/api/ims/plan", json=body)
    assert response.status_code == 200, response.text
    plan = response.json()
    assert plan["summary"]["actions"]["accept"] >= 0
    assert any(a["ims"]["invoice_number"] for a in plan["actions"])


def test_ims_plan_requires_ims_upload(client, records):
    body = {"gstin": "", "period_fp": PERIOD, "ims": [], "books": records["books"]}
    response = client.post("/api/ims/plan", json=body)
    assert response.status_code == 422
    assert "IMS" in response.json()["detail"]


def test_rule37a_tracker_and_export(client, records):
    statuses = _parse(client, "status3b", "supplier_3b_smoke.csv")
    body = {"gstin": "27ZZZZZ0001Z1Z0", "books": records["books"], "statuses": statuses}
    response = client.post("/api/rule37a/tracker", json=body)
    assert response.status_code == 200, response.text
    tracker = response.json()
    assert tracker["status_uploaded"] == len(statuses)
    assert "reversal_total" in tracker["summary"]

    export = client.post("/api/rule37a/export", json=body)
    assert export.status_code == 200
    assert export.text.splitlines()[0].startswith("State,")


def test_claim_check(client, records):
    safe = client.post(
        "/api/claims/check",
        json={"two_b": records["two_b"], "planned_credit": 1},
    )
    assert safe.status_code == 200
    assert safe.json()["warning"] == ""

    over = client.post(
        "/api/claims/check",
        json={"two_b": records["two_b"], "planned_credit": 10_000_000},
    )
    assert over.json()["warning"]
    assert over.json()["safe_amount"] > 0


def test_exports(client, records):
    ok = client.post(
        "/api/export/items",
        json={
            "items": [
                {
                    "id": "i1", "bucket": "2b_only", "status": "open",
                    "owner": None, "due_date": None, "notes": None,
                    "two_b": records["two_b"][0], "books": [],
                }
            ]
        },
    )
    assert ok.status_code == 200
    assert ok.text.splitlines()[0].startswith("id,bucket,status")

    ims = _parse(client, "ims", "ims_sample.csv")
    body = {"gstin": "27ZZZZZ0001Z1Z0", "period_fp": PERIOD, "ims": ims, "books": records["books"]}
    csv_export = client.post("/api/ims/export?format=csv", json=body)
    assert csv_export.status_code == 200
    assert "Suggested Action" in csv_export.text
    json_export = client.post("/api/ims/export?format=json", json=body)
    assert json_export.status_code == 200
    assert json_export.headers["content-type"].startswith("application/json")
