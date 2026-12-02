"""Generate synthetic GST fixtures in the REAL public GSTR-2B JSON shape.

    python tools/synth_gen.py

The envelope and field names below were cross-checked against three independent
public samples stored in docs/reference/schema_samples/ (see SOURCES.md). All
values are fake. Output goes to tests/synthetic/ by default.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path
from typing import Any

SEED = 20261201
RECIPIENT_GSTIN = "27ZZZZZ0001Z1Z0"
FP = "112025"
FY = "2025-26"
GEN_DT = "01-12-2025"

SUPPLIERS: list[tuple[str, str, str]] = [
    ("09", "09ZZZZZ0002Z1Z7", "Supplier A (synthetic)"),
    ("27", "27ZZZZZ0003Z1Z3", "Supplier B (synthetic)"),
    ("19", "19ZZZZZ0004Z1Z8", "Supplier C (synthetic)"),
    ("27", "27ZZZZZ0005Z1Z1", "Supplier D (synthetic)"),
]

# case_id -> (supplier index, document type, corruption, 2B table)
SCENARIOS: list[tuple[str, int, str, str, str]] = [
    ("C01", 0, "Invoice", "exact", "b2b"),
    ("C02", 1, "Invoice", "exact", "b2b"),
    ("C03", 2, "Invoice", "docno_typo", "b2b"),
    ("C04", 3, "Invoice", "date_shift", "b2b"),
    ("C05", 0, "Invoice", "value_diff", "b2b"),
    ("C06", 2, "Invoice", "tax_head_swap", "b2b"),
    ("C07", 1, "Invoice", "books_only", "b2b"),
    ("C08", 3, "Invoice", "2b_only", "b2b"),
    ("C09", 0, "Credit Note", "credit_note", "cdnr"),
    ("C10", 1, "Debit Note", "debit_note", "cdnr"),
    ("C11", 2, "Invoice", "amendment", "b2ba"),
    ("C12", 3, "Invoice", "duplicate", "b2b"),
    ("C13", 0, "Invoice", "exact", "b2b"),
    ("C14", 1, "Invoice", "docno_typo", "b2b"),
    ("C15", 2, "Invoice", "exact", "b2b"),
    ("C16", 1, "Invoice", "isd", "isd"),
    ("C17", 3, "Invoice", "import", "impg"),
]

REASON = {
    "exact": "EXACT", "docno_typo": "DOCNO_TYPO", "date_shift": "DATE_SHIFT",
    "value_diff": "VALUE_DIFF", "tax_head_swap": "TAX_HEAD_SWAP",
    "books_only": "MISSING_IN_2B", "2b_only": "MISSING_IN_PR",
    "credit_note": "EXACT", "debit_note": "EXACT", "amendment": "AMENDMENT",
    "duplicate": "DUPLICATE_IN_PR", "isd": "EXACT", "import": "EXACT",
}

PR_HEADERS = [
    "GSTIN of Supplier/ECO", "Trade/Legal name", "Type of inward supplies",
    "Document type", "Document number", "Document date", "Taxable value (₹)",
    "Integrated tax (₹)", "Central tax (₹)", "State/ UT tax (₹)", "Cess (₹)",
]


@dataclass(frozen=True)
class Doc:
    case_id: str
    supplier_idx: int
    doc_type: str
    number: str
    dt: date
    txval: float
    pos: str
    table: str
    igst: float
    cgst: float
    sgst: float
    cess: float = 0.0
    original_number: str | None = None
    original_date: date | None = None
    rchrg: str = "N"


def money(x: float) -> float:
    return round(x + 1e-9, 2)


def clean_doc(case_id: str, supplier_idx: int, doc_type: str, table: str, rng: random.Random) -> Doc:
    state = SUPPLIERS[supplier_idx][0]
    txval = money(rng.choice([10000, 25500, 50000, 73500, 100000, 148250]) + rng.randrange(0, 1000))
    if state == RECIPIENT_GSTIN[:2]:
        cgst = sgst = money(txval * 0.09)
        igst = 0.0
    else:
        igst = money(txval * 0.18)
        cgst = sgst = 0.0
    original = "B-88" if table == "b2ba" else None
    return Doc(
        case_id=case_id, supplier_idx=supplier_idx, doc_type=doc_type,
        number=f"INV/2025/{case_id[1:]}", dt=date(2025, 11, rng.randint(1, 28)),
        txval=txval, pos=state, table=table, igst=igst, cgst=cgst, sgst=sgst,
        original_number=original,
        original_date=date(2025, 10, 28) if original else None,
    )


def build_cases(seed: int) -> tuple[list[Doc], list[Doc], list[dict]]:
    rng = random.Random(seed)
    in_2b: list[Doc] = []
    in_pr: list[Doc] = []
    truth: list[dict] = []

    for case_id, supplier_idx, doc_type, corruption, table in SCENARIOS:
        clean = clean_doc(case_id, supplier_idx, doc_type, table, rng)
        if corruption == "import":
            # A bill of entry is the document number in both the 2B and the books,
            # and imports always carry IGST (the impg table has no CGST/SGST).
            clean = replace(
                clean, number=f"BE/2025/{case_id[1:]}",
                igst=float(money(clean.txval * 0.18)), cgst=0.0, sgst=0.0,
            )
        pr_doc = clean
        if corruption == "docno_typo":
            pr_doc = replace(clean, number=clean.number.replace("INV/", "INV-"))
        elif corruption == "date_shift":
            pr_doc = replace(clean, dt=clean.dt + timedelta(days=1))
        elif corruption == "value_diff":
            pr_doc = replace(clean, txval=money(clean.txval + 1000))
        elif corruption == "tax_head_swap" and clean.igst:
            half = money(clean.igst / 2)
            pr_doc = replace(clean, igst=0.0, cgst=half, sgst=half)

        if corruption != "books_only":
            in_2b.append(clean)
        if corruption != "2b_only":
            in_pr.append(pr_doc)
        if corruption == "duplicate":
            in_pr.append(pr_doc)

        bucket = (
            "matched" if corruption in {"exact", "credit_note", "debit_note", "amendment", "isd", "import"}
            else "books_only" if corruption == "books_only"
            else "2b_only" if corruption == "2b_only"
            else "matched_with_differences"
        )
        truth.append({
            "case_id": case_id, "scenario": corruption, "bucket": bucket,
            "reason_code": REASON[corruption],
            "supplier_gstin": SUPPLIERS[supplier_idx][1],
            "document_type": doc_type,
            "document_number_2b": clean.number if corruption != "books_only" else None,
            "document_number_pr": pr_doc.number if corruption != "2b_only" else None,
            "taxable_value_2b": clean.txval if corruption != "books_only" else None,
            "taxable_value_pr": pr_doc.txval if corruption != "2b_only" else None,
        })
    return in_2b, in_pr, truth


def item_payload(doc: Doc) -> dict:
    return {
        "num": 1, "rt": 18, "txval": doc.txval, "igst": doc.igst,
        "cgst": doc.cgst, "sgst": doc.sgst, "cess": doc.cess,
    }


def doc_payload(doc: Doc) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "dt": doc.dt.strftime("%d-%m-%Y"),
        "val": money(doc.txval + doc.igst + doc.cgst + doc.sgst + doc.cess),
        "pos": doc.pos,
        "rev": doc.rchrg,
        "itcavl": "Y",
        "rsn": "",
        "typ": {"Invoice": "R", "Credit Note": "C", "Debit Note": "D"}[doc.doc_type],
        "items": [item_payload(doc)],
    }
    if doc.table == "b2ba":
        payload = {"oinum": doc.original_number, "oidt": doc.original_date.strftime("%d-%m-%Y"), **payload}
    if doc.table == "cdnra":
        payload = {"ontnum": doc.original_number, "ontdt": doc.original_date.strftime("%d-%m-%Y"), **payload}
    if doc.table == "impg":
        return {
            "refdt": doc.dt.strftime("%d-%m-%Y"), "portcode": "INNSA1",
            "benum": doc.number, "bedt": doc.dt.strftime("%d-%m-%Y"),
            "isamd": "N", "txval": doc.txval, "igst": doc.igst, "cess": doc.cess,
        }
    if doc.table == "isd":
        return {
            "doctyp": "ISD", "docnum": doc.number, "docdt": doc.dt.strftime("%d-%m-%Y"),
            "oinvnum": "", "oinvdt": "", "itcelg": "Y", "txval": doc.txval,
            "igst": doc.igst, "cgst": doc.cgst, "sgst": doc.sgst, "cess": doc.cess,
        }
    return {
        ("inum" if doc.doc_type == "Invoice" else "ntnum"): doc.number,
        **({"suptyp": "R"} if doc.doc_type != "Invoice" else {}),
        **payload,
    }


def build_2b(docs: list[Doc], seed: int) -> dict:
    grouped: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for doc in docs:
        _state, gstin, name = SUPPLIERS[doc.supplier_idx]
        if doc.table == "impg":
            grouped["impg"]["_"].append(doc_payload(doc))
            continue
        key = "doclist" if doc.table == "isd" else ("nt" if doc.table in {"cdnr", "cdnra"} else "inv")
        grouped[doc.table][gstin].append({
            "ctin": gstin, "trdnm": name, "supfildt": "10-12-2025", "supprd": FP,
            key: doc_payload(doc),
        })

    docdata: dict[str, list[dict]] = {}
    for table, suppliers in grouped.items():
        if table == "impg":
            docdata[table] = suppliers["_"]
            continue
        blocks = []
        for gstin, rows in suppliers.items():
            key = next(k for k in rows[0] if k in {"inv", "nt", "doclist"})
            blocks.append({
                "ctin": gstin, "trdnm": rows[0]["trdnm"],
                "supfildt": "10-12-2025", "supprd": FP,
                key: [row[key] for row in rows],
            })
        docdata[table] = blocks

    return {
        "chksum": "SYNTHETIC",  # marks the file as fake without breaking the schema
        "data": {
            "gstin": RECIPIENT_GSTIN, "rtnprd": FP, "version": "1.0",
            "gendt": GEN_DT, "docdata": docdata,
        },
    }


def pr_row(doc: Doc) -> list:
    _, gstin, name = SUPPLIERS[doc.supplier_idx]
    return [
        gstin, name, "B2B", doc.doc_type, doc.number,
        doc.dt.strftime("%d/%m/%Y"), doc.txval, doc.igst, doc.cgst, doc.sgst, doc.cess,
    ]


def write_outputs(out: Path, seed: int) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    in_2b, in_pr, truth = build_cases(seed)

    (out / "sample_2b.json").write_text(
        json.dumps(build_2b(in_2b, seed), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (out / "sample_purchase_register.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(PR_HEADERS)
        for doc in in_pr:
            w.writerow(pr_row(doc))

    truth_columns = [
        "case_id", "bucket", "reason_code", "supplier_gstin",
        "document_number_2b", "document_number_pr", "taxable_value_2b", "taxable_value_pr",
    ]
    with (out / "expected_reconciliation.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(truth_columns)
        for case in truth:
            w.writerow([case[k] for k in truth_columns])

    (out / "ground_truth.json").write_text(json.dumps({
        "synthetic": True, "seed": seed, "recipient_gstin": RECIPIENT_GSTIN,
        "period": FP, "financial_year": FY,
        "schema_source": "docs/reference/schema_samples/",
        "buckets": ["matched", "matched_with_differences", "books_only", "2b_only"],
        "cases": truth,
        "totals": {
            "documents_2b": len(in_2b), "documents_pr": len(in_pr),
            "taxable_value_2b": money(sum(d.txval for d in in_2b)),
            "taxable_value_pr": money(sum(d.txval for d in in_pr)),
        },
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    try:
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Purchase Register"
        ws.append(PR_HEADERS)
        for doc in in_pr:
            ws.append(pr_row(doc))
        wb.save(out / "sample_purchase_register.xlsx")
    except ImportError:
        pass

    generated_names = [
        "sample_2b.json", "sample_purchase_register.csv", "sample_purchase_register.xlsx",
        "expected_reconciliation.csv", "ground_truth.json",
    ]
    manifest = {"files": {
        name: {"sha256": hashlib.sha256((out / name).read_bytes()).hexdigest(),
               "bytes": (out / name).stat().st_size}
        for name in generated_names if (out / name).exists()
    }}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--out", type=Path, default=Path(__file__).parents[1] / "tests" / "synthetic")
    args = parser.parse_args()
    manifest = write_outputs(args.out, args.seed)
    print(f"Wrote {len(manifest['files'])} synthetic fixture files to {args.out}")


if __name__ == "__main__":
    main()
