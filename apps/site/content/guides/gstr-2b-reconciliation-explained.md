---
title: GSTR-2B reconciliation explained
summary: What GSTR-2B contains, how it differs from the purchase register, and how firms reconcile the two without guesswork.
published: 2026-12-01
reviewed: 2026-12-01
---

GSTR-2B is the static, auto-drafted input tax credit statement the GST portal generates for a
return period. Reconciliation is the work of comparing it with the client's own purchase
records and explaining every difference.

## What 2B contains

The statement is organised into tables rather than one flat list. The ones that usually
matter for a purchase review are supplies from registered persons, amendments to those
invoices, credit and debit notes, and their amendments. There are also sections for input
service distributor documents and for imports.

> Source: GSTR-2B download and Matching Offline Tool documentation, GST portal
> (`gst.gov.in`). The tables and the official matching parameters are described in the
> official Matching Offline Tool manual.

## What the purchase register contains

The client's books record the same purchases, but the format is whatever the accounting
software exports. Names, date formats and invoice numbers rarely match the portal exactly.
This is why reconciliation is a data problem before it is a tax problem.

## The comparison

The official offline matcher compares seven parameters: supplier GSTIN, document type,
document number, document date, total taxable value, total tax, and tax head-wise amounts.
A practical rule is to only compare documents from the same supplier.

## Practical order of work

1. Get the 2B JSON for the period and the purchase register for the same period.
2. Match invoice by invoice within each supplier.
3. Separate exact matches from differences, and from documents that exist on only one side.
4. Chase the exceptions before the filing deadline, not after.
5. Keep a record of what was resolved and how.

## Where this tool fits

The tool performs steps 1 to 3 with fixed rules and gives every decision a reason. A CA
reviews the output and decides what to do.

## Not covered here

Whether a particular credit is admissible, and how a specific notice should be answered,
depend on facts and on the law in force. Those are matters for the CA. Where this guide needs
a rule that has not been checked against an official source, it says so instead of stating it.
