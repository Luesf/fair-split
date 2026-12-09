from collections import defaultdict
from uuid import UUID

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.domain.settlement import Transfer, settle

ANA, BEN, CAM, DEV = (UUID(int=i) for i in range(1, 5))


def test_single_payer_everyone_pays_the_payer() -> None:
    transfers = settle({ANA: 3000, BEN: -1000, CAM: -2000})
    assert transfers == [Transfer(CAM, ANA, 2000), Transfer(BEN, ANA, 1000)]


def test_two_payers() -> None:
    transfers = settle({ANA: 1500, BEN: 500, CAM: -1000, DEV: -1000})
    # Largest debtor ties (CAM, DEV) go to the earlier person.
    assert transfers == [
        Transfer(CAM, ANA, 1000),
        Transfer(DEV, ANA, 500),
        Transfer(DEV, BEN, 500),
    ]


def test_everyone_settled_needs_no_transfers() -> None:
    assert settle({ANA: 0, BEN: 0}) == []
    assert settle({}) == []


def test_rejects_balances_that_do_not_sum_to_zero() -> None:
    with pytest.raises(ValueError):
        settle({ANA: 100, BEN: -99})


@st.composite
def balanced(draw: st.DrawFn) -> dict[UUID, int]:
    amounts = draw(st.lists(st.integers(-1_000_000, 1_000_000), min_size=1, max_size=50))
    # The last person absorbs the difference so the balances sum to zero.
    amounts[-1] -= sum(amounts)
    return {UUID(int=i): amount for i, amount in enumerate(amounts)}


@given(balanced())
def test_transfers_settle_every_balance(balances: dict[UUID, int]) -> None:
    net: dict[UUID, int] = defaultdict(int, balances)
    for t in settle(balances):
        net[t.from_id] += t.amount_cents
        net[t.to_id] -= t.amount_cents
    assert all(amount == 0 for amount in net.values())


@given(balanced())
def test_at_most_n_minus_one_transfers_all_positive(balances: dict[UUID, int]) -> None:
    transfers = settle(balances)
    non_zero = sum(1 for amount in balances.values() if amount != 0)
    assert len(transfers) <= max(non_zero - 1, 0)
    for t in transfers:
        assert t.amount_cents > 0
        assert t.from_id != t.to_id
        assert balances[t.from_id] < 0 < balances[t.to_id]


@given(st.lists(st.integers(1, 1_000_000), min_size=1, max_size=49))
def test_single_creditor_gets_one_transfer_per_debtor(debts: list[int]) -> None:
    payer = UUID(int=0)
    balances = {payer: sum(debts)} | {UUID(int=i + 1): -d for i, d in enumerate(debts)}
    transfers = settle(balances)
    assert len(transfers) == len(debts)
    assert all(t.to_id == payer and t.amount_cents == -balances[t.from_id] for t in transfers)
