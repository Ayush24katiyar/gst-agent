# GST ITC Resolution Tool: Implementation Plan

Version 1, December 2026. Companion to WHAT\_NOT\_TO\_DO.md. Re-read that file before each phase.

## 1. What the product does (one paragraph)

A tool for CA firms that compares the government's invoice list (GSTR-2B) with the client's purchase records, shows every mismatch, tracks each one until it is fixed, warns before filing if the planned credit claim is higher than the government's list supports, and keeps the evidence. Later it drafts replies to ITC mismatch notices from that evidence. The CA reviews and signs everything. The tool never files anything and never decides legal eligibility.

## 2. What "feed the AI" means here

There are two different AIs in this project, and each needs different inputs.

**A. The AI that helps you write code (your coding assistant).** It needs a project brief, the domain rules, the data shapes, and the tests. Without these it will guess, and guesses in tax software become bugs. Section 4 lists what to give it in each phase.

**B. The AI inside the product (used only for notice reading, notice drafting and supplier messages).** It needs the notice text, the stored evidence, and excerpts from your law library with IDs and effective dates. It must never be asked to match invoices or decide eligibility. Section 4, Phase 5 lists its inputs.

**Privacy rule for both:** never paste real client data into any AI chat or tool unless you have written permission from the CA and have checked the provider's data-retention terms. Use synthetic or properly anonymised data.

## 3. Phase overview

| Phase | Weeks (solo, approximate) | Goal | Main exit test |
| --- | --- | --- | --- |
| 0. Ground truth | 1-2 | Real data and real conversations | 2+ partners committed, real files in hand |
| 1. Foundations and parsers | 3-4 | Read files into one clean internal format | Golden-file parser tests pass |
| 2. Matcher and test harness | 5-7 | Reliable, explainable matching | Precision bar met on labeled real data |
| 3. Resolution workspace | 8-12 | Track and fix mismatches, pre-filing check | One real client-month run end to end |
| 4. Pilot and decide | 13-17 | Learn if it is a business | Go or stop by pre-written criteria |
| 5. Notice module | 18-23 | Evidence-based reply drafts, validated citations | Blind CA review finds no critical errors |
| 6. Harden and sell | 24+ | Security, connectors, pricing | Security review done, first paying customers |

Adjust the weeks to your available hours. Do not skip a phase's exit test to save time.

## 4. The phases in detail

### Phase 0: Ground truth (weeks 1-2)

**Goal:** know the domain from real files and real people before writing code.

**Tasks**

- Do 8-10 CA conversations. Ask who owns a mismatch in their engagement, how long a client's reconciliation takes today, and whether they would pay for prevention or only for faster replies.
- Get 3 design partners. Ask each for one anonymised 2B file and purchase register, with written permission.
- Read a real 2B JSON file and write down every field you will use.
- Check against official GST portal and CBIC sources: how IMS affects 2B, what triggers the automatic notices (DRC-01B, DRC-01C) and their response deadlines. Mark each fact VERIFIED with its source, or UNVERIFIED.
- Use gstreconcile.in and gstnoticeai.com for an hour each and write down their gaps.
- Write your kill criteria now (see Phase 4).

**Tests and checks**

- At least 5 of 10 interviewees describe the pain unprompted.
- Every domain fact in your notes has a source or is marked UNVERIFIED.

**Exit:** 2+ partners committed to share data and try the tool, real files in hand, a one-page domain notes document.

**Feed the AI:** nothing yet, apart from using it to prepare interview questions and to explain terms. Do not paste any partner data.

### Phase 1: Foundations and parsers (weeks 3-4)

**Goal:** turn messy input files into one clean internal format.

**Tasks**

- Define the internal invoice record: supplier GSTIN, invoice number (raw and normalised), invoice date, taxable value, each tax head, document type (invoice, credit note, debit note), period, source file and row.
- Write parsers for the 2B JSON, and for Excel and CSV purchase registers with a column-mapping step.
- Return clear errors for malformed files, wrong periods, missing columns and duplicate rows. Never fail silently.
- Set up the repository, CI, linting, and a seed set of synthetic files.

**Tests**

- Golden-file tests: a fixed input file must always produce a fixed output.
- Malformed-input tests: empty file, wrong schema, missing GSTIN, negative amounts, huge files, odd date formats, blank rows.
- Round-trip test: parsed data exported back to Excel matches the source totals exactly.
- Totals check: sum of parsed taxable value and tax equals the file's own totals, where the file provides them.

**Exit:** all parser tests pass on synthetic data and on at least one real partner file.

**Feed the AI (coding assistant)**

- The project brief (see the end of this section).
- The internal invoice record definition.
- The real 2B field list you wrote in Phase 0, and a synthetic sample file with the same structure.
- The list of failure cases above, as test requirements. Ask it to write the tests before the parser.

### Phase 2: Matcher and test harness (weeks 5-7)

**Goal:** a deterministic, explainable matcher scored automatically.

**Tasks**

- Normalise invoice numbers (case, punctuation, leading zeros), dates and amounts.
- Block by supplier GSTIN so comparisons stay within one supplier.
- Score candidate pairs (invoice number similarity, date gap, amount difference, tax-head consistency) and assign one-to-one with a strict threshold.
- Add grouped matches (several entries against one invoice, or the reverse) with a small size cap.
- Put a reason code and a confidence tier on every decision. Low confidence goes to the review queue.
- Output the buckets: matched, matched with differences, in books only, in 2B only.
- Build the synthetic data generator: take a clean invoice set and corrupt it with known ground truth (typos, splits, merges, date shifts, tax-head swaps, dropped rows, duplicates).
- Have a CA hand-label about 200 rows from real data as a second test set.

**Tests**

- Normalisation table tests, for example "INV/001", "inv-1" and "0001" produce the same key.
- Property tests: results do not depend on row order, running twice gives identical output, one invoice is never matched twice.
- Synthetic suite with automatic scoring of precision (share of auto-matches that are correct), recall, and share left for review.
- Real labeled set scored the same way.
- Regression gate in CI: the build fails if precision drops below your bar or review-queue size grows past your limit.
- Explainability test: every decision has a human-readable reason.

**Bar:** set the precision target with your CA partners before you start measuring. Auto-matches must be very reliable, because a wrong match gets silently claimed while a missed match gets reviewed. Do not claim a number publicly until the real labeled set supports it.

**Exit:** the bar is met on both the synthetic and the real labeled sets, and a CA agrees the review queue size is workable.

**Feed the AI (coding assistant)**

- The normalisation examples, including ugly real-world ones from your partner files (anonymised).
- The scoring rules in plain words and the reason codes list.
- The synthetic corruption types as a spec for the generator.
- Failing tests first, then ask for the smallest change that passes them. Ask it to explain each threshold it chooses and show how to tune it.
- Do not ask it to decide eligibility rules. Those are configurable flags the CA controls.

### Phase 3: Resolution workspace (weeks 8-12)

**Goal:** the part that makes this more than a free matcher.

**Tasks**

- Web app with firm, client and period structure, uploads, and a results screen with the buckets.
- Mismatch items: owner (supplier contact, client, CA team), status, notes, attachments, due date.
- Supplier chase message drafts (a small LLM use) that the CA edits and sends outside the tool.
- Pre-filing check: the CA enters the planned credit claim, the tool compares it with the safe amount supported by 2B and warns if it is higher.
- Append-only audit log: who did what to which item and when.
- Login, role-based access, tenant isolation enforced in the database, encryption at rest, Excel export of everything.
- A private pilot deployment.

**Tests**

- Tenant isolation: a deliberate attempt to read another firm's data through every endpoint must fail.
- Audit log: entries cannot be edited or deleted through the app.
- Pre-filing arithmetic: hand-computed cases verified by a CA, including amendments and credit notes.
- End-to-end test: upload, match, create items, resolve, export.
- Log scan: no GSTINs, invoice contents or notice text appear in logs or error reports.
- Deletion test: deleting a client removes its files and records.
- Usability test: a CA completes one real client-month while you watch silently.

**Exit:** one partner runs one real client-month end to end and you measure hours before and after.

**Feed the AI (coding assistant)**

- The data model (firm, client, GSTIN, period, items, audit log) and the isolation rule.
- The security requirements from WHAT\_NOT\_TO\_DO.md as acceptance criteria.
- The pre-filing rule written as a formula with worked examples verified by a CA.

**Feed the AI (inside the product, for chase messages):** the mismatch facts only (supplier name, invoice number, date, amount, what is missing) and a short tone instruction. No other client data.

### Phase 4: Pilot and decide (weeks 13-17)

**Goal:** learn whether people will use and pay for this.

**Tasks**

- Run all partners on several clients for at least two filing cycles.
- Log every manual workaround, wrong match and feature request.
- Fix only the top issues. Add a feature only if two partners ask for it.
- Ask for a small paid commitment.

**Measurements**

- Hours per client-month before and after, on the same clients.
- Share of mismatches resolved before filing.
- Number of wrong auto-matches found by users (target zero unnoticed).
- Whether partners keep using it without reminders.

**Kill criteria (write them in Phase 0, then honour them):** for example, if fewer than 2 of 3 partners would pay after two cycles, or hours saved are under what makes the price worthwhile, stop or pivot.

**Exit (go):** at least 2 partners keep using it and agree to pay.

### Phase 5: Notice module (weeks 18-23, only after a go)

**Goal:** reply drafts built from the stored evidence, with citations that can be trusted.

**Tasks**

- Build the law library from official sources only (the Act, rules, CBIC notifications and circulars). Store each provision with an ID, text, source and effective dates.
- Notice reading: OCR plus field extraction (notice type, period, demand, sections cited, deadline).
- Link the notice's demand to the stored mismatch items for that client and period.
- Draft generation for ITC mismatch notices only, grounded in retrieved library entries and the evidence.
- Citation validator, as ordinary code: every cited provision must exist in the library and be in force for the tax period, otherwise the draft is blocked.
- Review screen with sources beside the text, visible placeholders where facts are missing, Word export.

**Tests**

- Extraction accuracy on a set of real or realistic notices (scanned, digital, photographed), scored field by field.
- Validator tests with deliberately wrong citations: nonexistent section, repealed provision, out-of-period circular, misquoted number. All must be blocked.
- Red-team prompts that try to make the model invent a provision or a fact. The draft must show a placeholder or refuse.
- Blind review: CAs compare 20+ drafts against their own replies and list every error. Track how much they edit.

**Exit:** no critical errors in the blind review, validator catches every planted bad citation, and edit effort trends down.

**Feed the AI (inside the product)**

- The notice text (after OCR) and the extracted fields.
- The evidence for that client and period (matched, unmatched and resolved items, with invoice numbers).
- The retrieved law library excerpts, each with its ID and effective dates.
- A fixed reply structure (facts, point-by-point response, legal basis, relief requested).
- Hard instructions: use only the supplied facts and excerpts, cite by library ID, leave a placeholder for anything missing, never state a conclusion on eligibility as certain.

**Feed the AI (coding assistant):** the validator rules, the effective-date model, and the list of bad-citation test cases above.

### Phase 6: Harden and sell (weeks 24+)

- Independent security review, privacy policy and terms, and proper legal advice on data protection obligations.
- Tally connector, multi-client dashboards, IMS support once you know how that data can be obtained.
- Pricing based on measured pilot results.
- Backups, monitoring, incident process, and a documented way for customers to export or delete their data.

## 5. The project brief to give your coding assistant

Keep one file at the root of the repository and paste or attach it at the start of every session. It should contain:

1. The one-paragraph product definition from Section 1.
2. The non-negotiable rules: matching is deterministic code, no LLM decisions on matching or eligibility, citations only from the law library, no real client data in prompts or logs.
3. A short glossary: GSTIN, GSTR-2B, ITC, purchase register, reconciliation, notice, IMS, and what each means in this project.
4. The internal invoice record and database model.
5. The current phase, its goal, and its exit tests.
6. How to work: write the tests first, make small changes, explain each decision, and ask when a domain rule is unclear instead of guessing.

## 6. Working rules for you

- Before accepting AI-written code in the matcher or validator, run the regression suite and read the diff.
- When the AI states a tax rule, treat it as UNVERIFIED until you have checked an official source or a CA.
- Keep a running log of domain facts with their source and a verified or unverified flag.
- Review your phase against WHAT\_NOT\_TO\_DO.md on the last day of each phase.

## 7. Immediate next steps

1. Draft the outreach message and interview script for CAs.
2. Book the first 3 conversations this week.
3. Create the repository and the project brief file, so Phase 1 can start the moment you have a real 2B file.



8. Technical build plan
This section turns the phases above into concrete engineering work. The stack is a suggestion for a solo builder who wants to move fast; change any piece you know better.
8.1 Stack
• Language and API: Python 3.12, FastAPI, Pydantic for the internal invoice record.
• Database: Postgres with row-level security for tenant isolation, SQLAlchemy and Alembic for models and migrations.
• Jobs: a simple queue (RQ or Celery with Redis) for file parsing and matching runs.
• Front end: React, Vite, TypeScript.
• Files: S3-compatible object storage, encrypted at rest. Local MinIO in development.
• Tests: pytest, plus Hypothesis for property tests on the matcher.
• Dev setup: Docker Compose, one command to start everything.
• Matcher as a standalone package with no web dependencies, so it can be tested alone and rewritten in another language later if profiling ever shows a need.
8.2 Repository layout
gst-tool/
  PROJECT_BRIEF.md        # the brief for your coding assistant (Section 5)
  WHAT_NOT_TO_DO.md
  docs/domain-notes.md    # every domain fact, marked VERIFIED or UNVERIFIED, with source
  packages/recon_core/    # parsers, normalisation, matcher, reason codes (no web code)
  apps/api/               # FastAPI: auth, tenancy, items, audit log, claims check
  apps/web/               # React front end
  tools/synth_gen.py      # synthetic data generator with known ground truth
  tests/
    golden/               # fixed input and expected output files
    synthetic/            # generated suites
    labeled/              # anonymised real data, gitignored, stays on your machine
  infra/docker-compose.yml
8.3 Core data model
• firms, users, roles: who can see what.
• clients, gstins, periods: firm owns clients, a client has one or more GSTINs, each GSTIN has monthly periods.
• uploads: source file, type (2B JSON, 2B Excel, register, 3B), checksum, uploader, timestamp.
• invoices: the internal record, with source (2B or books), raw and normalised invoice number, supplier GSTIN, date, values, tax heads, document type, upload and row reference.
• match_runs and match_pairs: one run per client and period; each pair stores the two invoice IDs, confidence tier and reason codes.
• mismatch_items: bucket, owner, status, due date, notes, attachments.
• item_events: append-only audit log of every change to an item.
• claims: the planned credit entered by the CA, the safe amount computed from 2B, and the warning shown.
• Later: notices, law_entries (with effective dates), drafts, citation_checks.
Every table carries firm_id, and row-level security uses it. Write the cross-firm access test as soon as the first table exists.
8.4 Matcher specification (outline)
for each client, period:
  normalise(all invoices)            # number, date, amounts, GSTIN format
  group by supplier GSTIN            # blocking: only compare within a supplier
  for each supplier group:
    tier 1: exact key match          # same number, date, amount
    tier 2: normalised-number match  # INV/001 == inv-1 == 0001
    tier 3: tolerant match           # date gap, rounding, tax-head swap, scored
    tier 4: grouped match            # small sets whose totals equal one invoice
    leftovers -> review queue
  every decision stores: tier, score, reason codes
  output buckets: matched, matched-with-differences, books-only, 2B-only
Rules: one invoice is never matched twice; results do not depend on row order; thresholds live in configuration; the tool never says a credit is allowed, only what evidence it found.
8.5 Task breakdown for the first eight weeks
Weeks 1-2 (alongside Phase 0)
• Create the repository, CI, linting, type checking and the Docker Compose setup.
• Write PROJECT_BRIEF.md and docs/domain-notes.md.
• Draft the outreach message and interview script and book the first conversations.
• Obtain at least one real 2B file and one purchase register.
Weeks 3-4 (Phase 1)
• Define the internal invoice record and write its tests.
• Write the 2B JSON parser from the real file, with golden tests.
• Write the Excel and CSV register parser with a column-mapping step.
• Add the malformed-input tests and clear error messages.
• Add the totals check between parsed data and file totals.
Weeks 5-7 (Phase 2)
• Normalisation functions with table tests.
• Supplier blocking and tier 1 and 2 matching.
• Tier 3 scoring and one-to-one assignment.
• Tier 4 grouped matching with a size cap.
• Reason codes and confidence tiers.
• Synthetic data generator, then the scoring script that reports precision, recall and review-queue size.
• Regression gate in CI.
• Score on the CA-labeled real set and agree the precision bar with your partners.
Week 8
• Review against WHAT_NOT_TO_DO.md, fix what the scoring exposed, and demo the matcher output to a partner CA on their own file.
• Decide whether Phase 2 exit is met before starting the workspace.
8.6 CI gates (every change)
1.  Lint and type check pass.
2.  Unit, golden and property tests pass.
3.  Matcher regression: precision and review-queue size stay within agreed limits on the synthetic and labeled sets.
4.  Cross-firm access test passes.
5.  A scan of test logs finds no GSTINs, invoice numbers or notice text.
6.  Dependency vulnerability check has no unresolved high-severity issues.
8.7 Definition of done for any task
• Tests written first and passing.
• Any new domain rule has a source in domain-notes.md or is marked UNVERIFIED.
• Reason codes added for any new matching behaviour.
• No sensitive data in logs or error messages.
• Short note in the changelog about what changed and why.****