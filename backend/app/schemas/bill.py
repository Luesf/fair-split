"""Request and response bodies for bills. Amounts are integer cents (ARCHITECTURE.md section 7)."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.domain.bill import BillStatus
from app.schemas.participant import ClaimOut, ParticipantOut

# Input limits (ARCHITECTURE.md section 14).
MAX_ITEMS = 200
# $10,000,000.00: far above any restaurant bill, and keeps sums well inside BIGINT.
MAX_AMOUNT_CENTS = 1_000_000_000

Cents = Annotated[int, Field(ge=0, le=MAX_AMOUNT_CENTS)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
ItemName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
CurrencyCode = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]


class StrictInput(BaseModel):
    # strict: no silent conversions, so 10.5 or "10" is rejected instead of becoming 10.
    # forbid: unknown fields are an error, so clients cannot set fields they should not.
    model_config = ConfigDict(strict=True, extra="forbid")


class ItemIn(StrictInput):
    name: ItemName
    price_cents: Cents


class BillCreate(StrictInput):
    title: Title
    currency: CurrencyCode = Field(description="ISO 4217 code, e.g. USD")
    items: list[ItemIn] = Field(min_length=1, max_length=MAX_ITEMS)
    subtotal_cents: Cents
    tax_cents: Cents
    tip_cents: Cents
    total_cents: Cents


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    price_cents: int
    position: int


class BillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str
    currency: str
    subtotal_cents: int
    tax_cents: int
    tip_cents: int
    total_cents: int
    status: BillStatus
    version: int
    created_at: datetime
    expires_at: datetime
    items: list[ItemOut]
    participants: list[ParticipantOut]
    claims: list[ClaimOut]


class BillCreated(BaseModel):
    share_token: str
    # Shown once. Only its hash is stored with the bill (ARCHITECTURE.md section 9).
    admin_token: str
    bill: BillOut
