"""File parsers. Each returns the same internal InvoiceRecord shape."""

from recon_core.parsers.gstr2b import parse_gstr2b
from recon_core.parsers.ims import parse_ims
from recon_core.parsers.purchase_register import parse_purchase_register
from recon_core.parsers.supplier_3b import parse_supplier_3b_status

__all__ = ["parse_gstr2b", "parse_ims", "parse_purchase_register",
           "parse_supplier_3b_status"]
