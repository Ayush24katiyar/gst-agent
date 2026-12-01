"""Reason codes and their human-readable explanations.

Every matcher decision must carry at least one code; every code must have text a
CA can read without inspecting the code.
"""

EXACT = "EXACT"
DOCNO_TYPO = "DOCNO_TYPO"
DATE_SHIFT = "DATE_SHIFT"
VALUE_DIFF = "VALUE_DIFF"
TAX_HEAD_SWAP = "TAX_HEAD_SWAP"
TAX_AMOUNT_DIFF = "TAX_AMOUNT_DIFF"
FUZZY_NUMBER = "FUZZY_NUMBER"
AMENDMENT = "AMENDMENT"
CREDIT_NOTE = "CREDIT_NOTE"
DEBIT_NOTE = "DEBIT_NOTE"
DUPLICATE_IN_PR = "DUPLICATE_IN_PR"
GROUPED_TOTAL = "GROUPED_TOTAL"
MISSING_IN_2B = "MISSING_IN_2B"
MISSING_IN_PR = "MISSING_IN_PR"
REVIEW_LOW_CONFIDENCE = "REVIEW_LOW_CONFIDENCE"

REASONS = {
    EXACT: "All seven official match parameters agree",
    DOCNO_TYPO: "Document number differs only by case, punctuation or leading zeros",
    DATE_SHIFT: "Document date differs but is inside the configured tolerance",
    VALUE_DIFF: "Taxable value differs beyond the configured tolerance",
    TAX_HEAD_SWAP: "Total tax agrees but the tax heads differ (for example IGST vs CGST+SGST)",
    TAX_AMOUNT_DIFF: "Total tax differs beyond the configured tolerance",
    FUZZY_NUMBER: "Document numbers are similar but not identical",
    AMENDMENT: "The 2B entry is an amendment of an earlier document",
    CREDIT_NOTE: "The document is a credit note",
    DEBIT_NOTE: "The document is a debit note",
    DUPLICATE_IN_PR: "Several books rows refer to the same 2B document",
    GROUPED_TOTAL: "A group of books rows totals to one 2B document",
    MISSING_IN_2B: "Present in the books but absent from 2B",
    MISSING_IN_PR: "Present in 2B but absent from the books",
    REVIEW_LOW_CONFIDENCE: "Score is below the auto-match threshold; a CA must review",
}

DIFFERENCE_CODES = {
    DOCNO_TYPO, DATE_SHIFT, VALUE_DIFF, TAX_HEAD_SWAP, TAX_AMOUNT_DIFF,
    FUZZY_NUMBER, DUPLICATE_IN_PR,
}
