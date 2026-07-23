from typing import Optional
from pydantic import BaseModel


class InvoiceSchema(BaseModel):
    """
    Pydantic schema representing structured invoice information extracted from raw data.
    Provides backward compatibility for vendor_name mapping to seller_name.
    """
    invoice_number: Optional[str] = None
    order_id: Optional[str] = None
    seller_name: Optional[str] = None
    buyer_name: Optional[str] = None
    invoice_date: Optional[str] = None
    po_number: Optional[str] = None
    amount: Optional[float] = None
    currency: Optional[str] = None
    gst: Optional[float] = None

    def __init__(self, **data):
        # Support legacy/extracted 'vendor_name' key mapping to 'seller_name'
        if "vendor_name" in data and ("seller_name" not in data or data["seller_name"] is None):
            data["seller_name"] = data.pop("vendor_name")
        super().__init__(**data)

    @property
    def vendor_name(self) -> Optional[str]:
        return self.seller_name

    @vendor_name.setter
    def vendor_name(self, value: Optional[str]):
        self.seller_name = value