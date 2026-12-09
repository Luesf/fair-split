"""Per-person split of a bill (ARCHITECTURE.md section 7). Pure logic, no I/O."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from uuid import UUID

from app.domain.money import allocate


class SplitInvariantError(Exception):
    """Raised when the split would not add up to the bill total. Indicates a bug."""


@dataclass(frozen=True)
class Item:
    id: UUID
    price_cents: int


@dataclass(frozen=True)
class Share:
    items_cents: int
    tax_cents: int
    tip_cents: int

    @property
    def total_cents(self) -> int:
        return self.items_cents + self.tax_cents + self.tip_cents


@dataclass(frozen=True)
class Split:
    # Keyed by participant id, in the order the organizer added people.
    shares: dict[UUID, Share]
    # Items nobody has claimed yet, plus their part of tax and tip.
    unclaimed: Share

    @property
    def is_fully_claimed(self) -> bool:
        return self.unclaimed.items_cents == 0


def compute_split(
    items: Sequence[Item],
    participant_ids: Sequence[UUID],
    claims: Iterable[tuple[UUID, UUID]],
    tax_cents: int,
    tip_cents: int,
) -> Split:
    """Split items, tax and tip between participants.

    `participant_ids` must be in the order the organizer added people; it breaks ties.
    `claims` are (item_id, participant_id) pairs. An item claimed by k people is split
    into k parts; tax and tip are split in proportion to each person's item subtotal.
    """
    if len(set(participant_ids)) != len(participant_ids):
        raise ValueError("participant ids must be unique")
    if len({item.id for item in items}) != len(items):
        raise ValueError("item ids must be unique")
    if any(item.price_cents < 0 for item in items) or tax_cents < 0 or tip_cents < 0:
        raise ValueError("amounts must not be negative")

    position = {participant_id: i for i, participant_id in enumerate(participant_ids)}
    claimers: dict[UUID, set[UUID]] = {item.id: set() for item in items}
    for item_id, participant_id in claims:
        if item_id not in claimers:
            raise ValueError("claim refers to an unknown item")
        if participant_id not in position:
            raise ValueError("claim refers to an unknown participant")
        claimers[item_id].add(participant_id)

    subtotals = dict.fromkeys(participant_ids, 0)
    unclaimed_items = 0
    for item in items:
        # Sorted by organizer order, so leftover cents go to earlier people on ties.
        owners = sorted(claimers[item.id], key=position.__getitem__)
        if not owners:
            unclaimed_items += item.price_cents
            continue
        for owner, part in zip(owners, allocate(item.price_cents, [1] * len(owners)), strict=True):
            subtotals[owner] += part

    # The unclaimed bucket comes last, so it loses ties to real people.
    weights = [*subtotals.values(), unclaimed_items]
    tax_parts = allocate(tax_cents, weights)
    tip_parts = allocate(tip_cents, weights)

    shares = {
        participant_id: Share(subtotals[participant_id], tax_parts[i], tip_parts[i])
        for i, participant_id in enumerate(participant_ids)
    }
    unclaimed = Share(unclaimed_items, tax_parts[-1], tip_parts[-1])

    expected = sum(item.price_cents for item in items) + tax_cents + tip_cents
    actual = sum(share.total_cents for share in shares.values()) + unclaimed.total_cents
    if actual != expected:
        raise SplitInvariantError(f"split adds up to {actual}, expected {expected}")

    return Split(shares=shares, unclaimed=unclaimed)
