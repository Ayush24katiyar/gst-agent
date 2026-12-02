# Sample data — November 2025 (period 112025)

Fake but realistic files for testing the full workflow end to end. All files
parse with the real parsers in `packages/recon_core` and were smoke-tested
against them.

## Files

| File | Upload as | Covers |
| --- | --- | --- |
| `gstr2b_nov2025.json` | GSTR-2B (kind=2b) | Portal 2B download (b2b, b2ba, cdnr, cdnra, impg) |
| `purchase_register_nov2025.csv` | Purchase register (kind=books) | The client's books (CSV path) |
| `purchase_register_nov2025.xlsx` | Purchase register (kind=books) | Same data as the CSV, Excel path |
| `ims_nov2025.csv` | IMS download (kind=ims) | Portal IMS download with actions taken |
| `supplier_3b_status_nov2025.csv` | Rule 37A status | Supplier GSTR-3B filing status |

## Scenario

Supplier GSTINs used: Alpha `27AAAAA0000A1Z5`, Beta `27BBBBB0000B1Z9`,
Gamma `27CCCCC0000C1Z3`, Delta `27DDDDD0000D1Z1`, Epsilon `27EEEEE0000E1Z5`,
Zeta `27FFFFF0000F1Z7`. Recipient GSTIN in the 2B envelope: `29ABCDE1234F1Z5`.

Expected match outcomes (verified with the real matcher):

| 2B document | Books | Outcome |
| --- | --- | --- |
| Alpha INV-101, INV-102 | same | Tier 1 exact |
| Beta INV-200 | `INV-0200` | Tier 2, DOCNO_TYPO (leading zero) |
| Beta INV-201 | IGST 2160 vs CGST+SGST 1080+1080 | TAX_HEAD_SWAP, medium |
| Beta INV-202 (amended) | tax 600+600 vs 675+675 | TAX_AMOUNT_DIFF + AMENDMENT |
| Gamma INV-300 | date 15/11 vs 17/11 | DATE_SHIFT, medium |
| Epsilon INV-500 | taxable 40000 vs 40500 | VALUE_DIFF, review |
| Zeta INV-600 | `INV-6001` | Tier 3 FUZZY_NUMBER, review |
| Gamma CN-200 | same | Tier 1 exact credit note |
| Alpha CN-101 (amended CN) | tax 120+120 vs 135+135 | TAX_AMOUNT_DIFF + AMENDMENT |
| BOE-1234 (import) | no supplier GSTIN | Tier 1 exact |
| Alpha INV-103, Delta INV-400, Gamma CN-201 | missing in books | In 2B, not in books |
| Delta INV-700, Beta CN-100, Alpha INV-104 | not in 2B | In books, not in 2B |

IMS actions: Delta INV-400 is Rejected with no ITC; Zeta INV-600 is Pending;
Beta and Epsilon have not filed GSTR-3B (Rule 37A reversal due on their rows).

## How to use in the UI

1. Start the API and web UI (see repo README).
2. Create a client and a GSTIN, then a return period with `fp = 112025`.
3. In the period workspace, upload:
   - `gstr2b_nov2025.json` with kind **2B**
   - `purchase_register_nov2025.csv` (or the `.xlsx`) with kind **books**
   - `ims_nov2025.csv` with kind **IMS**
4. Run the matcher, then explore the mismatch queue, match decisions,
   IMS actions and the pre-filing check.
5. On the GSTIN, upload `supplier_3b_status_nov2025.csv` under Rule 37A.

Via the API (no auth needed), the same flow is:

```powershell
$client = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/clients `
  -ContentType application/json -Body '{"name":"Demo Client"}'
$gstin = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/clients/$($client.id)/gstins" `
  -ContentType application/json -Body '{"gstin":"29ABCDE1234F1Z5"}'
$period = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/gstins/$($gstin.id)/periods" `
  -ContentType application/json -Body '{"fp":"112025"}'

curl.exe -X POST -F "file=@sample-data/gstr2b_nov2025.json" `
  "http://localhost:8000/api/periods/$($period.id)/uploads?kind=2b"
curl.exe -X POST -F "file=@sample-data/purchase_register_nov2025.csv" `
  "http://localhost:8000/api/periods/$($period.id)/uploads?kind=books"
curl.exe -X POST -F "file=@sample-data/ims_nov2025.csv" `
  "http://localhost:8000/api/periods/$($period.id)/uploads?kind=ims"

Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/periods/$($period.id)/match-runs"
Invoke-RestMethod -Uri "http://localhost:8000/api/periods/$($period.id)/items"
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/periods/$($period.id)/ims/actions"
```

This is synthetic data; no real GSTINs or client information are involved.
