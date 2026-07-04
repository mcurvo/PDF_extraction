"""Pydantic models defining the target extraction schema.

The Invoice model doubles as the JSON schema passed to the OpenAI
structured-outputs API, so the LLM is constrained to produce exactly
this shape.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class LineItem(BaseModel):
    """A single billable row on an invoice."""

    description: str = Field(description="What was sold or billed")
    quantity: float = Field(description="Number of units")
    unit_price: float = Field(description="Price per unit")
    amount: float = Field(description="Extended total for this line (quantity x unit_price)")


class Invoice(BaseModel):
    """Structured representation of one invoice document."""

    vendor: str = Field(description="Name of the company issuing the invoice")
    invoice_number: str = Field(description="Invoice identifier as printed on the document")
    date: str = Field(description="Invoice issue date in ISO format YYYY-MM-DD")
    line_items: list[LineItem] = Field(description="All billable rows on the invoice")
    subtotal: float = Field(description="Sum of line item amounts before tax")
    tax: float = Field(description="Total tax charged; 0 if none shown")
    total: float = Field(description="Grand total due")
    currency: str = Field(description="ISO 4217 currency code, e.g. USD, EUR, BRL")
    notes: Optional[str] = Field(
        default=None,
        description="Payment terms or other remarks printed on the invoice, if any",
    )
