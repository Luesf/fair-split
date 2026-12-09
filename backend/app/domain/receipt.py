"""Receipt reconciliation (ARCHITECTURE.md section 7, rule 7). Pure logic, no I/O."""

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Reconciliation:
    # Positive means the receipt's printed amount is higher than what the parts add up to.
    subtotal_difference_cents: int
    total_difference_cents: int

    @property
    def adds_up(self) -> bool:
        return self.subtotal_difference_cents == 0 and self.total_difference_cents == 0


def reconcile(
    item_prices_cents: Sequence[int],
    subtotal_cents: int,
    tax_cents: int,
    tip_cents: int,
    total_cents: int,
) -> Reconciliation:
    """Check that items add up to the subtotal and subtotal + tax + tip to the total."""
    return Reconciliation(
        subtotal_difference_cents=subtotal_cents - sum(item_prices_cents),
        total_difference_cents=total_cents - (subtotal_cents + tax_cents + tip_cents),
    )
