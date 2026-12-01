"""Anonymise partner files before they enter the repository or any AI tool.

Rules enforced here (from GST ITC Resolution Tool Implementation Plan, s2/s4):
  * structure is never changed - only string values are replaced;
  * the same real supplier always gets the same fake id;
  * invoice numbers, dates and other "messiness" are left untouched;
  * the reverse mapping is written to a private file that must stay out of git.

    python tools/anonymise.py INPUT.csv OUTPUT.csv --mapping private/map.json
    python tools/anonymise.py INPUT.json OUTPUT.json --mapping private/map.json --names "Acme Traders"
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

GSTIN_RE = re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)[6-9]\d{9}(?!\d)")

MAPPING_KINDS = ("gstins", "names", "emails", "phones")


def empty_mapping() -> dict[str, dict[str, str]]:
    return {kind: {} for kind in MAPPING_KINDS}


def load_mapping(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return empty_mapping()
    data = json.loads(path.read_text(encoding="utf-8"))
    mapping = empty_mapping()
    for kind in MAPPING_KINDS:
        mapping[kind] = dict(data.get(kind, {}))
    return mapping


def save_mapping(path: Path, mapping: dict[str, dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(mapping, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


@dataclass
class Anonymiser:
    mapping: dict[str, dict[str, str]] = field(default_factory=empty_mapping)
    counts: dict[str, int] = field(default_factory=lambda: {k: 0 for k in MAPPING_KINDS})

    def token(self, kind: str, original: str) -> str:
        if original in self.mapping[kind]:
            return self.mapping[kind][original]
        n = len(self.mapping[kind]) + 1
        if kind == "gstins":
            token = f"{original[:2]}ANONM{n:04d}Z1Z0"
        else:
            token = f"REDACTED_{kind.upper()[:-1]}_{n:03d}"
        self.mapping[kind][original] = token
        return token

    def register_names(self, names: list[str]) -> None:
        for name in names:
            name = name.strip()
            if name:
                self.token("names", name)

    def transform_text(self, text: str) -> str:
        def gstin_sub(m: re.Match[str]) -> str:
            self.counts["gstins"] += 1
            return self.token("gstins", m.group(0))

        def email_sub(m: re.Match[str]) -> str:
            self.counts["emails"] += 1
            return self.token("emails", m.group(0))

        def phone_sub(m: re.Match[str]) -> str:
            self.counts["phones"] += 1
            return self.token("phones", m.group(0))

        result = GSTIN_RE.sub(gstin_sub, text)
        result = EMAIL_RE.sub(email_sub, result)
        result = PHONE_RE.sub(phone_sub, result)
        # Longest first so "Acme Traders Pvt Ltd" wins over "Acme Traders".
        for name in sorted(self.mapping["names"], key=len, reverse=True):
            token = self.mapping["names"][name]
            if name in result:
                self.counts["names"] += result.count(name)
                result = result.replace(name, token)
        return result

    def transform_json(self, value: Any) -> Any:
        """Walk values only; dict keys (the file's schema) are never touched."""
        if isinstance(value, dict):
            return {key: self.transform_json(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self.transform_json(item) for item in value]
        if isinstance(value, str):
            return self.transform_text(value)
        return value

    def transform_csv(self, rows: list[list[str]]) -> list[list[str]]:
        if not rows:
            return rows
        header, rest = rows[0], rows[1:]  # column names stay exactly as they are
        return [header] + [[self.transform_text(cell) for cell in row] for row in rest]

    def transform_xlsx(self, path: Path, output: Path) -> None:
        from openpyxl import load_workbook

        wb = load_workbook(path)
        for ws in wb.worksheets:
            for row in ws.iter_rows():
                for cell in row:
                    if cell.data_type == "f" or not isinstance(cell.value, str):
                        continue  # formulas and non-strings are structure, not data
                    cell.value = self.transform_text(cell.value)
        wb.save(output)


def anonymise_file(
    input_path: Path,
    output_path: Path,
    anonymiser: Anonymiser,
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    if input_path.resolve() == output_path.resolve():
        raise ValueError("OUTPUT must differ from INPUT; refusing to overwrite the original")

    suffix = input_path.suffix.lower()
    if suffix == ".json":
        data = json.loads(input_path.read_text(encoding="utf-8"))
        result = anonymiser.transform_json(data)
        if not dry_run:
            output_path.write_text(
                json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
    elif suffix == ".csv":
        with input_path.open("r", newline="", encoding="utf-8-sig") as fh:
            rows = list(csv.reader(fh))
        result = anonymiser.transform_csv(rows)
        if not dry_run:
            with output_path.open("w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerows(result)
    elif suffix in {".xlsx", ".xlsm"}:
        if dry_run:
            raise ValueError("dry-run is not supported for .xlsx; write to a scratch path instead")
        anonymiser.transform_xlsx(input_path, output_path)
        result = None
    else:
        text = input_path.read_text(encoding="utf-8")
        result = anonymiser.transform_text(text)
        if not dry_run:
            output_path.write_text(result, encoding="utf-8")

    return {
        "input": str(input_path),
        "output_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest()
        if output_path.exists() and not dry_run
        else None,
        "input_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
        "replacements": dict(anonymiser.counts),
        "dry_run": dry_run,
        "generated_at": datetime.now(UTC).isoformat(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--mapping",
        type=Path,
        default=Path("private/anonymisation-map.json"),
        help="private reverse-mapping file (must be gitignored, never shared)",
    )
    parser.add_argument(
        "--names",
        nargs="*",
        default=[],
        help="exact business names/addresses to redact (register them before processing)",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    mapping = load_mapping(args.mapping)
    anonymiser = Anonymiser(mapping=mapping)
    anonymiser.register_names(args.names)
    manifest = anonymise_file(args.input, args.output, anonymiser, dry_run=args.dry_run)

    if not args.dry_run:
        save_mapping(args.mapping, anonymiser.mapping)
        manifest_path = args.output.with_suffix(args.output.suffix + ".manifest.json")
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {args.output}; manifest at {manifest_path}")
    else:
        print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
