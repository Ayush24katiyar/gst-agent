# What not to do

Re-read this before each phase. These are the guardrails from the implementation plan.

## The product must never

- File a return, submit anything to the GST portal, or send messages to suppliers by itself.
- Decide whether a credit is legally admissible. It reports evidence only; the CA decides.
- Use an LLM to match invoices, score eligibility, or choose a bucket.
- Cite a provision that is not in the law library or was not in force for the tax period.
- Treat an unverified tax rule as fact. Mark it UNVERIFIED in `docs/domain-notes.md`.
- Skip a phase's exit test to save time.
- Ship tenant isolation as a front-end-only check; it must be enforced in the database.
- Allow audit-log entries to be edited or deleted through the application.
- Log GSTINs, invoice contents, notice text, or any client data.

## While building

- Do not paste real client data into any AI tool without written permission and a checked
  retention policy. Use synthetic or anonymised data.
- Do not invent GSTR-2B field names. Verify them against a real file and record the source.
- Do not build the web app, Postgres schema or React front end before the matcher passes its
  exit tests — that work belongs to Phase 3.
- Do not add a feature unless two partners ask for it (Phase 4 rule).
- Do not claim a precision number publicly before the CA-labelled real set supports it.
