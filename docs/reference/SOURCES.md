# Reference sources and provenance

Retrieved **2026-12-01** from official Government of India / GSTN sites using the
browser MCP extension. These are public reference documents only — **no real client
data is present anywhere in this repository**.

Per the implementation plan (s6), every domain fact is marked VERIFIED (with a
source) or UNVERIFIED. Do not let an AI-stated tax rule into code while it is UNVERIFIED.

| Local file | Source URL | What it gives us | Status |
| --- | --- | --- | --- |
| `gst_matching_offline_tool_manual.pdf` | https://tutorial.gst.gov.in/downloads/matchingtool.pdf | GSTR-2B must be downloaded from the portal after login; the six official match categories and the seven match parameters | **VERIFIED** (downloaded from official tutorial site; see pp. 6, 8–10, 35–36) |
| `gst_invoice_upload_offline_utility_manual.pdf` | https://tutorial.gst.gov.in/downloads/invoiceuploadofflineutility.pdf | Official CSV/XLSX column conventions used by the returns offline tools | **VERIFIED** |
| `gstr3b_offline_utility_manual.pdf` | https://tutorial.gst.gov.in/downloads/gstr3bofflineutility.pdf | GSTR-3B credit-claim fields for the future pre-filing check | **VERIFIED** |
| `official_templates/PurchaseRegister_Template_v2.4.xlsx` | https://tutorial.gst.gov.in/offlineutilities/returns/Matching_Offline_Tool.zip | The **official** purchase register column headers and dropdown values (B2B, DE, SEZWP, SEZWOP; Invoice/Debit Note/Credit Note; DD/MM/YYYY dates) | **VERIFIED** — extracted from the official ZIP |
| `official_templates/FAQs and Manual_ Matching Offline Tool.pdf` | same ZIP | Match results, tolerance (0–10) and document-number approximation logic | **VERIFIED** |
| `official_templates/Readme.txt`, `official_templates/Change History.txt` | same ZIP | Template version and change history | **VERIFIED** |
| `schema_samples/gstr2b_public_sample_rihu20.json` | https://github.com/Rihu20/gst-recon (MIT) | Public sample in the real portal JSON format; used as the golden input at `tests/golden/gstr2b_sample.json` | **VERIFIED shape** (corroborated, not an official spec; see below) |
| `schema_samples/gstr2b_public_sample_gst-tools-demo.json` | https://github.com/MohmmadaliPatel/gst-tools-demo | README states samples are synthetic and "follow public GSTN (GSTR-2B JSON) specs" | **CORROBORATION only** (repo has no license file; not stored as golden data) |
| `schema_samples/gstr2b_public_sample_reconciler.json` | https://github.com/Sreenivas-Sadhu-Prabhakara/gstr2b-itc-reconciler (MIT) | Third independent sample of the same envelope | **VERIFIED shape** (corroborated) |
| `schema_samples/gstr2b_schema_gstn_api_variant.json` | https://github.com/quantavil/gstr-wala | Explicit JSON Schema titled "GSTN Official GSTR-2B JSON Auto-Drafted Statement Schema" — a **second envelope variant**: `{gstin, fp, data{docdata}}`, tax heads `iamt/camt/samt/csamt`, line items `itms[].itm_det` | **CORROBORATED VARIANT** (third-party schema, not an official download) |
| `schema_samples/gstr2b_official_shape_variant.json` | same repo | Example of that variant, including `impgsez` and `boe[].boenum` | **CORROBORATED VARIANT**; stored as golden input `tests/golden/gstr2b_api_shape_sample.json` |
| `schema_samples/gstr2b_itcguard_variant.json` | https://github.com/Pritish-23/ITC-Guard | Replica dataset of 20+ fictional invoices with messy names/numbers | **REPLICA DATA** — useful for matcher testing, not a portal file |
| `tests/synthetic/sample_2b.json` | generated locally by `tools/synth_gen.py` | Synthetic data in the verified envelope shape | **FAKE DATA** with verified field names |

The 83 MB ZIP also contained `GSTR2B_Offline_Matching_Tool_v2.9.exe`, which was not
kept (no use for a Windows installer in the test harness). Re-download from the URL
above if needed.

## Important limits

1. **A real GSTR-2B JSON cannot be fetched anonymously.** The official manual
   confirms you must log in at `Services > Returns > Returns Dashboard > GSTR-2B tile
   > Download JSON`. Real files must come from CA design partners under Phase 0
   with written permission (see `tools/intake_checklist.md`).
2. **The field names are corroborated, not officially published.** The public
   manuals document the tables and matching rules but not the JSON keys. Three
   independent public samples agree on `{chksum, data{gstin, rtnprd, version,
   gendt, docdata}}` and on keys such as `ctin`, `trdnm`, `supfildt`, `supprd`,
   `inv/nt/doclist`, `inum/ntnum/docnum`, `dt`, `val`, `pos`, `rev`, `itcavl`,
   `items[{num, rt, txval, igst, cgst, sgst,cess}]`, `oinum/oidt`, `ontnum/ontdt`.
   One sample labels dates `idt` and uses `supfilingdt`, so variants exist. Treat the
   shape as **VERIFIED for these samples** but confirm against a real partner file
   before treating it as universal (see `docs/domain-notes.md`).
3. The synthetic fixture is flagged with `chksum: "SYNTHETIC"` and must never be
   described as real ground truth. It exists only so Phase 1/2 work is not blocked
   while partners are being onboarded.
