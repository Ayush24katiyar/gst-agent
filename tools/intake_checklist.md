# Partner file intake checklist

Use this **every time** a CA partner sends real client files. The files themselves
belong in `tests/fixtures/partner_incoming/` (gitignored). Anonymised copies go into
`tests/fixtures/synthetic/` only if they are clearly labelled as anonymised, and the
private mapping file belongs in `private/` (gitignored, never shared).

## Before accepting a file

- [ ] Written permission from the CA to use the data for testing, dated and stored.
- [ ] Checked the AI provider's data-retention terms; no real data goes into any AI chat/tool without this.
- [ ] Recorded the source (firm, client, period, file type) in a private register — not in git.
- [ ] Original stored outside the repo, or in `tests/fixtures/partner_incoming/` which is gitignored.

## Before anonymising

- [ ] Decide the fake-ID scheme once and stick to it (the tool does this via `--mapping`).
- [ ] collect every business name / address that must be redacted and pass them with `--names`.
- [ ] Keep odd invoice numbers, date formats and column names **unchanged** — that messiness is what the parser must survive.

## Anonymise

```powershell
python tools/anonymise.py original_2b.json ..\private\anon_2b.json `
  --mapping ..\private\anonymisation-map.json `
  --names "Acme Traders Pvt Ltd" "Another Supplier LLP"
```

- [ ] Check the `.manifest.json`: replacement counts, input/output hashes.
- [ ] Grep the output for the original GSTINs and names — zero hits expected.
- [ ] Confirm the structure (keys, column headers, sheet names, number of rows) is unchanged.
- [ ] Confirm the same real supplier got the same fake ID in every file.
- [ ] Keep `private/anonymisation-map.json` out of git and out of every prompt.

## Using the anonymised files

- [ ] Give the coding assistant **one file at a time**, first asking it to describe the structure.
- [ ] Treat every field name inferred from a real file as VERIFIED; record it in `docs/reference/SOURCES.md`.
- [ ] Compare the structure against official documentation before writing a parser.
- [ ] Use the CA's finished reconciliation as the expected output for matcher tests.
- [ ] Never paste a real file into an AI tool "by mistake". If it happens, delete it from the chat and tell the CA.

## Deleting data

- [ ] Deleting a client means deleting its originals, anonymised copies and mapping entries.
- [ ] Confirm no copies remain in downloads, temp folders, or chat history.
