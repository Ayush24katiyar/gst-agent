---
title: Rule 37A explained: reversing ITC when GSTR-3B is missing
summary: What Rule 37A requires, when the reversal deadline falls, which documents it covers, and how to track it without guessing.
published: 2026-12-02
reviewed: 2026-12-02
---

Rule 37A of the CGST Rules requires a recipient to reverse input tax credit when a supplier
reported a document but did not file the corresponding GSTR-3B in time. The reversal is
reported in GSTR-3B Table 4(B)(2), and the credit can be re-claimed when the supplier finally
files.

## When does the reversal deadline fall?

The deadline is 30 September of the financial year following the one in which the document
was reported. For a document from FY 2025-26, that means 30 September 2026. The tool computes
the deadline per document and groups it by financial year.

## Which documents does Rule 37A cover?

It applies to invoices and debit notes that the supplier reported in GSTR-1 or IFF but for
which the corresponding GSTR-3B was not filed. Credit notes are excluded. The claimed-ITC
basis used by the tool is the tax total of the books row; a CA must confirm the amount
actually claimed on each document.

## What are the three states in the tracker?

- **Safe** — the supplier's GSTR-3B for that month is on file.
- **Reversal due** — the supplier reported the document but the GSTR-3B is not filed.
- **Unknown** — there is no filing-status row on file, so the CA must verify on the portal.

The tracker shows the deadline, a reason per document, and a supplier message you can copy
when chasing a filing.

## How do you use the tracker?

Upload the purchase register for each return period, then upload the supplier GSTR-3B
filing-status list (GSTIN, return period, status). The tracker joins the two and lists every
books document with its state. Re-check after a supplier files: re-upload the status list and
the state moves from reversal due to safe.

> Rule 37A applies to invoices and debit notes. This guide is general information, not
> advice; verify the position on the portal and with current CBIC material before acting on a
> specific client.

Related: [GSTR-2B reconciliation explained](/guides/gstr-2b-reconciliation-explained) and
[IMS explained](/guides/ims-explained).
