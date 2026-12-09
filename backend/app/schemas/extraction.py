"""The extracted receipt sent to the review screen. Nothing here is saved (ARCHITECTURE.md 13)."""

from pydantic import BaseModel


class ExtractedItemOut(BaseModel):
    name: str
    price_cents: int


class ExtractionOut(BaseModel):
    # null means "not found on the receipt": the review screen leaves the field for the
    # person to fill in or calculates it.
    currency: str | None
    items: list[ExtractedItemOut]
    subtotal_cents: int | None
    tax_cents: int | None
    tip_cents: int | None
    total_cents: int | None
