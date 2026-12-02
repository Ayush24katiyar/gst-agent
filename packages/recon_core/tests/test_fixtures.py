import csv
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parents[3]
GENERATED = Path(__file__).parent / "synthetic"


def load_generator():
    spec = importlib.util.spec_from_file_location("synth_gen", ROOT / "tools" / "synth_gen.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_generator_is_deterministic(tmp_path):
    generator = load_generator()
    generator.write_outputs(tmp_path / "a", generator.SEED)
    generator.write_outputs(tmp_path / "b", generator.SEED)
    for name in ("sample_2b.json", "sample_purchase_register.csv", "ground_truth.json"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes(), name


def test_ground_truth_covers_every_corruption_type():
    truth = json.loads((GENERATED / "ground_truth.json").read_text(encoding="utf-8"))
    scenarios = Counter(c["scenario"] for c in truth["cases"])
    assert scenarios["docno_typo"] == 2
    assert scenarios["date_shift"] == 1
    assert scenarios["value_diff"] == 1
    assert scenarios["tax_head_swap"] == 1
    assert scenarios["books_only"] == 1
    assert scenarios["2b_only"] == 1
    assert scenarios["duplicate"] == 1
    assert len(truth["cases"]) == 17
    assert Counter(c["bucket"] for c in truth["cases"]) == {
        "matched": 9, "matched_with_differences": 6, "books_only": 1, "2b_only": 1
    }


def test_purchase_register_uses_official_headers():
    with (GENERATED / "sample_purchase_register.csv").open(newline="", encoding="utf-8") as fh:
        header = next(csv.reader(fh))
    assert header[0:6] == [
        "GSTIN of Supplier/ECO", "Trade/Legal name", "Type of inward supplies",
        "Document type", "Document number", "Document date",
    ]


def test_manifest_hashes_match():
    manifest = json.loads((GENERATED / "MANIFEST.json").read_text(encoding="utf-8"))
    for name, info in manifest["files"].items():
        digest = hashlib.sha256((GENERATED / name).read_bytes()).hexdigest()
        assert digest == info["sha256"], name


def test_synthetic_2b_uses_the_real_envelope():
    data = json.loads((GENERATED / "sample_2b.json").read_text(encoding="utf-8"))
    assert data["chksum"] == "SYNTHETIC"
    assert set(data["data"]) == {"gstin", "rtnprd", "version", "gendt", "docdata"}
    assert set(data["data"]["docdata"]) == {"b2b", "b2ba", "cdnr", "isd", "impg"}
