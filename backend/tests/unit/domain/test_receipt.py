from hypothesis import given
from hypothesis import strategies as st

from app.domain.receipt import Reconciliation, reconcile


def test_receipt_that_adds_up() -> None:
    result = reconcile(
        [1000, 2500], subtotal_cents=3500, tax_cents=300, tip_cents=500, total_cents=4300
    )
    assert result == Reconciliation(0, 0)
    assert result.adds_up


def test_reports_both_differences() -> None:
    # Items sum to 3400 but the receipt says 3500; parts sum to 4300 but the total says 4250.
    result = reconcile([1000, 2400], 3500, 300, 500, 4250)
    assert result == Reconciliation(subtotal_difference_cents=100, total_difference_cents=-50)
    assert not result.adds_up


def test_empty_receipt_adds_up() -> None:
    assert reconcile([], 0, 0, 0, 0).adds_up


@given(
    st.lists(st.integers(0, 1_000_000), max_size=200),
    st.integers(0, 1_000_000),
    st.integers(0, 1_000_000),
)
def test_consistent_receipts_always_add_up(prices: list[int], tax: int, tip: int) -> None:
    subtotal = sum(prices)
    assert reconcile(prices, subtotal, tax, tip, subtotal + tax + tip).adds_up
