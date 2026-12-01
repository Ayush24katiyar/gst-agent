import csv
import hashlib
import json

from tools.anonymise import Anonymiser, anonymise_file, load_mapping, save_mapping

GSTIN = "09ZZZZZ0002Z1Z7"
NAME = "Acme Traders Pvt Ltd"


def test_same_gstin_always_gets_the_same_token():
    a = Anonymiser()
    first = a.transform_text(GSTIN)
    second = a.transform_text(f"supplier {GSTIN}")
    assert first in second
    assert a.counts["gstins"] == 2
    assert len(set(a.mapping["gstins"].values())) == 1


def test_json_structure_is_unchanged(tmp_path):
    source = {
        "gstin": "27ZZZZZ0001Z1Z0",
        "B2B": [{"ctin": GSTIN, "trdnm": NAME, "inv": [{"inum": "INV/001", "idt": "01-11-2025"}]}],
        "counts": {"matched": 3},
    }
    inp = tmp_path / "in.json"
    out = tmp_path / "out.json"
    inp.write_text(json.dumps(source), encoding="utf-8")

    anonymise_file(inp, out, Anonymiser())

    result = json.loads(out.read_text(encoding="utf-8"))
    assert list(result) == list(source)
    assert list(result["B2B"][0]) == list(source["B2B"][0])
    assert result["B2B"][0]["inv"][0]["inum"] == "INV/001"  # messiness preserved
    assert result["counts"] == {"matched": 3}  # non-string values untouched
    assert GSTIN not in out.read_text(encoding="utf-8")


def test_csv_headers_and_row_shape_are_unchanged(tmp_path):
    inp = tmp_path / "in.csv"
    out = tmp_path / "out.csv"
    with inp.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["GSTIN of Supplier/ECO", "Trade/Legal name", "Document number"])
        w.writerow([GSTIN, NAME, "INV/2025/01"])

    a = Anonymiser()
    a.register_names([NAME])
    manifest = anonymise_file(inp, out, a)

    with out.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    assert rows[0] == ["GSTIN of Supplier/ECO", "Trade/Legal name", "Document number"]
    assert len(rows) == 2
    assert rows[1][1] != NAME
    assert rows[1][2] == "INV/2025/01"
    assert manifest["replacements"]["gstins"] == 1
    assert manifest["input_sha256"]


def test_cli_writes_private_mapping_and_manifest(tmp_path):
    import subprocess
    import sys

    inp = tmp_path / "in.json"
    out = tmp_path / "out.json"
    mapping = tmp_path / "private" / "map.json"
    inp.write_text(json.dumps({"ctin": GSTIN, "name": NAME}), encoding="utf-8")

    subprocess.run(
        [sys.executable, "tools/anonymise.py", str(inp), str(out),
         "--mapping", str(mapping), "--names", NAME],
        check=True, capture_output=True, text=True,
    )

    assert mapping.exists()
    assert (tmp_path / "out.json.manifest.json").exists()
    assert NAME not in out.read_text(encoding="utf-8")
    assert GSTIN not in out.read_text(encoding="utf-8")
    second = subprocess.run(
        [sys.executable, "tools/anonymise.py", str(inp), str(tmp_path / "out2.json"),
         "--mapping", str(mapping), "--names", NAME],
        check=True, capture_output=True, text=True,
    )
    assert second.returncode == 0
    assert (tmp_path / "out.json").read_text(encoding="utf-8") == (tmp_path / "out2.json").read_text(encoding="utf-8")


def test_mapping_is_reused_across_files(tmp_path):
    mapping_path = tmp_path / "private" / "map.json"
    a = Anonymiser(mapping=load_mapping(mapping_path))
    a.register_names([NAME])
    save_mapping(mapping_path, a.mapping)

    b = Anonymiser(mapping=load_mapping(mapping_path))
    assert b.transform_text(NAME) == a.transform_text(NAME)


def test_names_emails_and_phones_are_redacted():
    a = Anonymiser()
    a.register_names([NAME])
    text = f"{NAME} billed {GSTIN}, contact accounts@example.com or 9876543210"
    result = a.transform_text(text)
    assert NAME not in result
    assert GSTIN not in result
    assert "accounts@example.com" not in result
    assert "9876543210" not in result
    assert a.counts == {"gstins": 1, "names": 1, "emails": 1, "phones": 1}


def test_original_file_is_never_modified(tmp_path):
    inp = tmp_path / "in.json"
    out = tmp_path / "out.json"
    inp.write_text(json.dumps({"ctin": GSTIN}), encoding="utf-8")
    before = hashlib.sha256(inp.read_bytes()).hexdigest()

    anonymise_file(inp, out, Anonymiser())

    assert hashlib.sha256(inp.read_bytes()).hexdigest() == before


def test_refuses_to_overwrite_the_original(tmp_path):
    path = tmp_path / "in.csv"
    path.write_text("a,b\n", encoding="utf-8")
    try:
        anonymise_file(path, path, Anonymiser())
    except ValueError as exc:
        assert "refusing to overwrite" in str(exc)
    else:
        raise AssertionError("expected a ValueError")
