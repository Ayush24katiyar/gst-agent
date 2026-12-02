"""The internal invoice record (implementation plan s1 and s8.3)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class InvoiceRecord(BaseModel):
    """One document from either GSTR-2B or the purchase register."""

    supplier_gstin: str
    supplier_name: str | None = None
    invoice_number: str = Field(description="raw document number as it appears in the file")
    invoice_number_normalised: str = Field(description="normalised key used for matching")
    invoice_date: date
    taxable_value: Decimal
    igst: Decimal = Decimal(0)
    cgst: Decimal = Decimal(0)
    sgst: Decimal = Decimal(0)
    cess: Decimal = Decimal(0)
    document_type: str = Field(description="invoice | credit note | debit note")
    period: str
    source: str = Field(description="2B | books")
    source_file: str
    source_row: int
    table: str | None = Field(default=None, description="b2b | b2ba | cdnr | cdnra | isd | impg")
    reversal: str | None = None
    itc_available: str | None = None
    ims_action: str | None = Field(
        default=None, description="IMS portal action already taken: A | R | P (none means No Action)"
    )

    @property
    def tax_total(self) -> Decimal:
        return self.igst + self.cgst + self.sgst + self.cess

    @property
    def grand_total(self) -> Decimal:
        return self.taxable_value + self.tax_total
