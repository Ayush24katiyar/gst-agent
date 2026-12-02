"""Golden-file and malformed-input tests for Phase 1 (plan s1 and s8.5)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from recon_core.errors import (
    DuplicateRowError,
    FileFormatError,
    InvalidValueError,
    MissingColumnError,
    WrongPeriodError,
)
from recon_core.parsers import parse_gstr2b, parse_purchase_register

GOLDEN = Path(__file__).parent / "gstr2b_sample.json"
API_SHAPE = Path(__file__).parent / "gstr2b_api_shape_sample.json"
SYNTHETIC = Path(__file__).parents[1] / "synthetic"


def test_golden_2b_produces_a_fixed_record():
    records = parse_gstr2b(GOLDEN)
    assert len(records) == 15
    first = records[0]
    assert first.supplier_gstin == "29AAPFU0939F1ZR"
    assert first.invoice_number == "INV/001/24-25"
    assert first.invoice_date.isoformat() == "2025-04-02"
    assert first.taxable_value == 10000
    assert first.igst == 1800
    assert first.document_type == "invoice"
    assert first.table == "b2b"
    assert first.source == "2B"


def test_golden_2b_totals():
    records = parse_gstr2b(GOLDEN)
    assert sum(r.taxable_value for r in records) == 162500
    assert sum(r.igst for r in records) == 27700
    assert sum(r.cgst for r in records) == 1115
    assert sum(r.sgst for r in records) == 1115
    assert {r.table for r in records} == {"b2b", "b2ba", "cdnr", "cdnra", "isd", "impg"}
    assert {r.document_type for r in records} == {"invoice", "credit note"}


def test_gstn_api_shape_variant_parses():
    records = parse_gstr2b(API_SHAPE, expected_period="042026")
    assert len(records) == 6
    assert records[0].invoice_number == "INV-2026-001"
    assert records[0].igst == 18000
    assert records[1].cgst == records[1].sgst == 3000
    assert records[2].document_type == "credit note"
    assert {r.table for r in records} == {"b2b", "b2ba", "cdnr", "isd", "impg", "impgsez"}
    assert records[0].source == "2B"


def test_synthetic_fixture_uses_the_same_shape_as_golden():
    records = parse_gstr2b(SYNTHETIC / "sample_2b.json")
    assert len(records) == 16
    assert {r.table for r in records} == {"b2b", "b2ba", "cdnr", "isd", "impg"}


def test_wrong_period_is_rejected():
    with pytest.raises(WrongPeriodError):
        parse_gstr2b(GOLDEN, expected_period="112025")


def test_missing_envelope_is_rejected(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"hello": "world"}), encoding="utf-8")
    with pytest.raises(FileFormatError, match="data"):
        parse_gstr2b(path)


def test_bad_date_is_rejected(tmp_path):
    raw = json.loads(GOLDEN.read_text(encoding="utf-8"))
    raw["data"]["docdata"]["b2b"][0]["inv"][0]["dt"] = "2025-04-02"
    path = tmp_path / "baddate.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(FileFormatError, match="date"):
        parse_gstr2b(path)


def test_csv_and_xlsx_purchase_registers_agree():
    csv_records = parse_purchase_register(SYNTHETIC / "sample_purchase_register.csv")
    xlsx_records = parse_purchase_register(SYNTHETIC / "sample_purchase_register.xlsx")
    def without_filename(records):
        return [{k: v for k, v in r.model_dump().items() if k != "source_file"} for r in records]
    assert without_filename(csv_records) == without_filename(xlsx_records)
    assert len(csv_records) == 17
    assert csv_records[0].source == "books"


def test_missing_column_is_rejected(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("Supplier,Amount\nAcme,100\n", encoding="utf-8")
    with pytest.raises(MissingColumnError):
        parse_purchase_register(path)


def test_negative_amount_is_rejected(tmp_path):
    path = tmp_path / "negative.csv"
    path.write_text(
        "GSTIN of Supplier/ECO,Document type,Document number,Document date,Taxable value\n"
        "09ZZZZZ0002Z1Z7,Invoice,INV/1,01/11/2025,-100\n", encoding="utf-8"
    )
    with pytest.raises(InvalidValueError):
        parse_purchase_register(path)


def test_strict_duplicates_can_be_rejected():
    with pytest.raises(DuplicateRowError):
        parse_purchase_register(SYNTHETIC / "sample_purchase_register.csv", strict_duplicates=True)


def test_error_messages_do_not_contain_client_values(tmp_path):
    raw = json.loads(GOLDEN.read_text(encoding="utf-8"))
    del raw["data"]["docdata"]
    path = tmp_path / "nodes.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(FileFormatError) as exc:
        parse_gstr2b(path)
    assert "29AAPFU0939F1ZR" not in str(exc.value)
    assert "Karnataka Traders" not in str(exc.value)
