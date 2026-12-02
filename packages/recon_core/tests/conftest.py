"""Shared factory for synthetic invoice records used across test modules."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from recon_core.models import InvoiceRecord
from recon_core.normalise import normalise_invoice_number


@pytest.fixture
def make_record():
    def make(
        source: str,
        row: int,
        number: str,
        *,
        taxable: int = 10000,
        igst: int = 0,
        cgst: int = 900,
        sgst: int = 900,
        cess: int = 0,
        gstin: str = "27AAAAA0000A1Z5",
        doc_type: str = "invoice",
        ims_action: str | None = None,
        itc_available: str | None = None,
        day: int = 5,
    ) -> InvoiceRecord:
        return InvoiceRecord(
            supplier_gstin=gstin,
            supplier_name="Alpha Traders",
            invoice_number=number,
            invoice_number_normalised=normalise_invoice_number(number),
            invoice_date=date(2025, 11, day),
            taxable_value=Decimal(taxable),
            igst=Decimal(igst),
            cgst=Decimal(cgst),
            sgst=Decimal(sgst),
            cess=Decimal(cess),
            document_type=doc_type,
            period="112025",
            source=source,
            source_file="",
            source_row=row,
            ims_action=ims_action,
            itc_available=itc_available,
        )

    return make
