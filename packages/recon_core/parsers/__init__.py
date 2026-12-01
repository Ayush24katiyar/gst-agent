"""File parsers. Each returns the same internal InvoiceRecord shape."""

from recon_core.parsers.gstr2b import parse_gstr2b
from recon_core.parsers.purchase_register import parse_purchase_register

__all__ = ["parse_gstr2b", "parse_purchase_register"]
