"""What a receipt extractor returns. Shared by the Claude extractor and the fake."""

from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel, Field


class ExtractedItem(BaseModel):
    name: str = Field(description="The item as printed, e.g. 'Margherita pizza'")
    price_cents: int = Field(description="Line total in cents (quantity times unit price)")


class ExtractedReceipt(BaseModel):
    """The structured output Claude must produce. Every value is untrusted until checked."""

    is_receipt: bool = Field(description="False if the image is not a restaurant receipt")
    currency: str | None = Field(description="ISO 4217 code such as USD, or null if unclear")
    items: list[ExtractedItem]
    subtotal_cents: int | None = Field(description="Printed subtotal, or null if not printed")
    tax_cents: int | None = Field(description="Total tax, or null if not printed")
    tip_cents: int | None = Field(description="Tip or service charge, or null if not printed")
    total_cents: int | None = Field(description="Printed total, or null if not printed")


@dataclass(frozen=True)
class Extraction:
    receipt: ExtractedReceipt
    model: str
    input_tokens: int
    output_tokens: int


class ExtractionError(Exception):
    """The extractor could not produce a receipt (API error, timeout, refusal, bad output)."""


class ReceiptExtractor(Protocol):
    def extract(self, image: bytes, media_type: str) -> Extraction: ...
