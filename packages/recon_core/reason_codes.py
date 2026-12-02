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
SUGGEST_ACCEPT = "SUGGEST_ACCEPT"
SUGGEST_REJECT = "SUGGEST_REJECT"
SUGGEST_PENDING = "SUGGEST_PENDING"
KEEP_ACCEPTED = "KEEP_ACCEPTED"
KEEP_REJECTED = "KEEP_REJECTED"
KEEP_PENDING = "KEEP_PENDING"
NOT_IN_BOOKS = "NOT_IN_BOOKS"
SUPPLIER_NOT_FILED = "SUPPLIER_NOT_FILED"
NO_ITC_ELIGIBLE = "NO_ITC_ELIGIBLE"
RULE37A_SAFE = "RULE37A_SAFE"
RULE37A_REVERSAL_DUE = "RULE37A_REVERSAL_DUE"
RULE37A_UNKNOWN = "RULE37A_UNKNOWN"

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
    SUGGEST_ACCEPT: "Clean match; accept in IMS so the ITC flows into GSTR-2B",
    SUGGEST_REJECT: "Reject in IMS; the ITC on this record should not be claimed",
    SUGGEST_PENDING: "Keep pending in IMS until the discrepancy is resolved",
    KEEP_ACCEPTED: "Already accepted on the portal; no change suggested",
    KEEP_REJECTED: "Already rejected on the portal; no change suggested",
    KEEP_PENDING: "Already pending on the portal; no change suggested",
    NOT_IN_BOOKS: "In IMS but not in the purchase register; verify before accepting",
    SUPPLIER_NOT_FILED: "In the books but absent from IMS; the supplier may not have filed GSTR-1/IFF",
    NO_ITC_ELIGIBLE: "The record carries no eligible ITC; rejecting avoids wrong credit",
    RULE37A_SAFE: "The supplier's GSTR-3B is filed; no reversal is required",
    RULE37A_REVERSAL_DUE: "The supplier's GSTR-3B is not filed; ITC reversal is required under Rule 37A",
    RULE37A_UNKNOWN: "The supplier's GSTR-3B filing status is not on file; verify on the portal",
}

DIFFERENCE_CODES = {
    DOCNO_TYPO, DATE_SHIFT, VALUE_DIFF, TAX_HEAD_SWAP, TAX_AMOUNT_DIFF,
    FUZZY_NUMBER, DUPLICATE_IN_PR,
}
