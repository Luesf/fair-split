"""Integer-cent allocation with the largest remainder method (ARCHITECTURE.md section 7).

All amounts are integer cents. No floats are used anywhere, so results are exact.
"""

from collections.abc import Sequence


def allocate(amount: int, weights: Sequence[int]) -> list[int]:
    """Split `amount` into parts proportional to `weights` that sum exactly to `amount`.

    Everyone first gets the rounded-down share. The cents left over go one each to the
    parts with the largest remainders; ties go to the earlier position, so callers pass
    weights in the order the organizer added people.

    If every weight is zero, the amount is split evenly instead, so the cents still
    add up (for example, a tax on a bill whose claimed items are all free).
    """
    if amount < 0:
        raise ValueError("amount must not be negative")
    if any(weight < 0 for weight in weights):
        raise ValueError("weights must not be negative")
    if not weights:
        if amount == 0:
            return []
        raise ValueError("cannot allocate a non-zero amount to no one")

    total_weight = sum(weights)
    if total_weight == 0:
        weights = [1] * len(weights)
        total_weight = len(weights)

    # Exact share of part i is amount * weight / total_weight = floor + remainder / total_weight.
    floors = [amount * weight // total_weight for weight in weights]
    remainders = [amount * weight % total_weight for weight in weights]

    leftover = amount - sum(floors)
    # Sort by largest remainder first, then by position, so ties are deterministic.
    by_remainder = sorted(range(len(weights)), key=lambda i: (-remainders[i], i))
    for i in by_remainder[:leftover]:
        floors[i] += 1
    return floors
