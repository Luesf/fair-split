"""Settle-up transfers (ARCHITECTURE.md section 8). Pure logic, no I/O."""

from collections.abc import Mapping
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class Transfer:
    from_id: UUID
    to_id: UUID
    amount_cents: int


def settle(balances: Mapping[UUID, int]) -> list[Transfer]:
    """Return transfers that bring every balance to zero.

    A balance is what a person paid minus what they owe: positive means they are owed
    money, negative means they owe. `balances` must be in the order the organizer added
    people; it breaks ties so the result is deterministic.

    Greedy method: repeatedly match the largest debtor with the largest creditor and
    transfer the smaller of the two amounts. Each transfer settles at least one person,
    so there are at most n - 1 transfers. This is not always the true minimum (that
    problem is NP-hard), but with a single payer it is optimal: everyone pays the payer.
    """
    if sum(balances.values()) != 0:
        raise ValueError("balances must sum to zero")

    order = {person: i for i, person in enumerate(balances)}
    remaining = {person: amount for person, amount in balances.items() if amount != 0}
    transfers: list[Transfer] = []

    while remaining:
        debtor = min(
            (p for p in remaining if remaining[p] < 0), key=lambda p: (remaining[p], order[p])
        )
        creditor = min(
            (p for p in remaining if remaining[p] > 0), key=lambda p: (-remaining[p], order[p])
        )
        amount = min(-remaining[debtor], remaining[creditor])
        transfers.append(Transfer(from_id=debtor, to_id=creditor, amount_cents=amount))

        remaining[debtor] += amount
        remaining[creditor] -= amount
        for person in (debtor, creditor):
            if remaining[person] == 0:
                del remaining[person]

    return transfers
