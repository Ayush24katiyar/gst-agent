"""Parser tests for the IMS download in Excel/CSV and JSON forms."""

from __future__ import annotations

from pathlib import Path

import pytest
from recon_core.errors import FileFormatError, MissingColumnError, WrongPeriodError
from recon_core.parsers.ims import parse_ims

FIXTURES = Path(__file__).parent / "synthetic"


def test_parse_ims_csv() -> None:
    records = parse_ims(FIXTURES / "ims_sample.csv")
    assert len(records) == 4  # section label rows are skipped
    assert all(r.source == "ims" for r in records)
    assert [r.ims_action for r in records] == [None, "A", "R", "P"]
    assert records[0].supplier_name == "Alpha Traders"
    assert records[0].itc_available == "Y"
    assert records[2].document_type == "credit note"
    assert records[2].itc_available == "N"


def test_parse_ims_json() -> None:
    records = parse_ims(FIXTURES / "ims_sample.json", expected_period="112025")
    assert len(records) == 3
    assert [r.ims_action for r in records] == [None, "A", "R"]
    assert records[1].ims_action == "A"
    assert records[2].document_type == "credit note"
    assert records[2].itc_available == "N"
    assert records[0].taxable_value == 15000


def test_parse_ims_json_wrong_period() -> None:
    with pytest.raises(WrongPeriodError):
        parse_ims(FIXTURES / "ims_sample.json", expected_period="122025")


def test_parse_ims_csv_missing_columns(tmp_path: Path) -> None:
    bad = tmp_path / "ims_bad.csv"
    bad.write_text("GSTIN of Supplier,Invoice Number\n27AAAAA0000A1Z5,INV-1\n", encoding="utf-8")
    with pytest.raises(MissingColumnError):
        parse_ims(bad)


def test_parse_ims_unsupported_format(tmp_path: Path) -> None:
    bad = tmp_path / "ims.txt"
    bad.write_text("not a real file", encoding="utf-8")
    with pytest.raises(FileFormatError):
        parse_ims(bad)


def test_parse_ims_empty_file(tmp_path: Path) -> None:
    bad = tmp_path / "ims_empty.csv"
    bad.write_text("", encoding="utf-8")
    with pytest.raises(FileFormatError):
        parse_ims(bad)
