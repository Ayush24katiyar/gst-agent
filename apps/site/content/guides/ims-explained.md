---
title: IMS explained for purchase reconciliation
summary: What the invoice management system is meant to do, how it interacts with 2B, and what is still unverified and needs a human check.
published: 2026-12-01
reviewed: 2026-12-01
---

The invoice management system (IMS) is the portal's mechanism for a recipient to act on
invoices recorded by suppliers, before those records feed into the auto-drafted statement.

## Why it matters for reconciliation

If a recipient can accept, reject or keep a record pending, then the statement a firm
reconciles against may reflect those actions rather than the supplier's raw filing. That
changes what "in 2B only" and "in books only" mean in practice.

## What is verified

**VERIFIED.** GSTR-2B is the static auto-drafted ITC statement generated for a return period,
and downloading it requires logging in to the GST portal.

> Source: GST portal Matching Offline Tool manual, download of GSTR-2B JSON from the returns
> dashboard.

## What is not yet verified

**UNVERIFIED.** The precise effect of IMS actions on the contents or timing of a given
period's GSTR-2B, including how a rejected or pending record is presented, has not been
confirmed against an official source for this project. Do not rely on any description of that
behaviour until it is checked with the GST portal documentation and a practitioner.

**UNVERIFIED.** Which IMS statuses map to which reconciliation buckets in this tool.

## How to use this page

Treat the first section as context and the second as a to-do list. A CA should confirm the
mechanics against the portal and current CBIC material before changing how a client's
reconciliation is run.

> Sources to check: GST portal IMS guidance at `gst.gov.in` and CBIC circulars at
> `cbic-gst.gov.in`.
