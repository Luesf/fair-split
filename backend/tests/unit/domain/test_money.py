import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.domain.money import allocate

amounts = st.integers(min_value=0, max_value=10_000_000)
weight_lists = st.lists(st.integers(min_value=0, max_value=1_000_000), min_size=1, max_size=50)


@pytest.mark.parametrize(
    ("amount", "weights", "expected"),
    [
        (1000, [1, 1, 1], [334, 333, 333]),  # $10 three ways: first person gets the extra cent
        (1001, [1, 1, 1], [334, 334, 333]),
        (100, [3000, 1000], [75, 25]),  # proportional to subtotals
        (10, [1, 2], [3, 7]),  # 3.33 and 6.67: the larger remainder (0.67) gets the cent
        (5, [0, 0], [3, 2]),  # all zero weights: split evenly
        (0, [1, 2, 3], [0, 0, 0]),
        (7, [1], [7]),
        (0, [], []),
    ],
)
def test_allocate_examples(amount: int, weights: list[int], expected: list[int]) -> None:
    assert allocate(amount, weights) == expected


@pytest.mark.parametrize(
    ("amount", "weights"),
    [(-1, [1]), (10, [1, -1]), (10, [])],
)
def test_allocate_rejects_invalid_input(amount: int, weights: list[int]) -> None:
    with pytest.raises(ValueError):
        allocate(amount, weights)


@given(amounts, weight_lists)
def test_parts_sum_to_amount(amount: int, weights: list[int]) -> None:
    assert sum(allocate(amount, weights)) == amount


@given(amounts, weight_lists)
def test_each_part_is_its_exact_share_rounded_down_or_up(amount: int, weights: list[int]) -> None:
    total_weight = sum(weights)
    effective = weights if total_weight else [1] * len(weights)
    total = sum(effective)
    for part, weight in zip(allocate(amount, weights), effective, strict=True):
        # part is floor or ceil of amount * weight / total, checked without division.
        assert (part - 1) * total < amount * weight <= (part + 1) * total
        assert part >= 0


@given(amounts, weight_lists)
def test_zero_weight_gets_nothing_when_others_have_weight(amount: int, weights: list[int]) -> None:
    if sum(weights) == 0:
        return
    for part, weight in zip(allocate(amount, weights), weights, strict=True):
        if weight == 0:
            assert part == 0


@given(amounts, st.integers(min_value=1, max_value=50))
def test_equal_weights_differ_by_at_most_one_cent_extra_cents_first(amount: int, k: int) -> None:
    parts = allocate(amount, [1] * k)
    assert max(parts) - min(parts) <= 1
    assert parts == sorted(parts, reverse=True)
