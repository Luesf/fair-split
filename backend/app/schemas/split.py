"""GET /bills/{share_token}/split response (ARCHITECTURE.md sections 7 and 8)."""

from uuid import UUID

from pydantic import BaseModel


class AmountsOut(BaseModel):
    items_cents: int
    tax_cents: int
    tip_cents: int
    total_cents: int


class PersonSplitOut(AmountsOut):
    participant_id: UUID
    display_name: str
    paid_cents: int


class TransferOut(BaseModel):
    from_participant_id: UUID
    to_participant_id: UUID
    amount_cents: int


class SplitOut(BaseModel):
    # The bill version this split was computed from (also its ETag).
    version: int
    currency: str
    people: list[PersonSplitOut]
    # Items nobody has claimed yet, with their share of tax and tip.
    unclaimed: AmountsOut
    is_fully_claimed: bool
    # Settle-up needs every item claimed and payments that cover the total.
    settle_up_ready: bool
    transfers: list[TransferOut]
