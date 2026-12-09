from uuid import UUID, uuid4

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.domain.split import Item, Share, compute_split

ANA, BEN, CAM = uuid4(), uuid4(), uuid4()


def test_shared_item_tax_and_tip_example() -> None:
    pizza = Item(uuid4(), 3000)
    beer = Item(uuid4(), 1000)
    split = compute_split(
        items=[pizza, beer],
        participant_ids=[ANA, BEN],
        claims=[(pizza.id, ANA), (pizza.id, BEN), (beer.id, BEN)],
        tax_cents=400,
        tip_cents=600,
    )
    # Ana: 1500 of 4000 in items; Ben: 2500 of 4000.
    assert split.shares[ANA] == Share(items_cents=1500, tax_cents=150, tip_cents=225)
    assert split.shares[BEN] == Share(items_cents=2500, tax_cents=250, tip_cents=375)
    assert split.unclaimed == Share(0, 0, 0)
    assert split.is_fully_claimed


def test_leftover_cents_go_to_earlier_people() -> None:
    item = Item(uuid4(), 1000)
    split = compute_split(
        [item], [ANA, BEN, CAM], [(item.id, CAM), (item.id, ANA), (item.id, BEN)], 0, 0
    )
    assert [split.shares[p].items_cents for p in (ANA, BEN, CAM)] == [334, 333, 333]


def test_unclaimed_items_carry_their_tax_and_tip() -> None:
    claimed, unclaimed = Item(uuid4(), 1000), Item(uuid4(), 1000)
    split = compute_split([claimed, unclaimed], [ANA], [(claimed.id, ANA)], 200, 100)
    assert split.shares[ANA] == Share(1000, 100, 50)
    assert split.unclaimed == Share(1000, 100, 50)
    assert not split.is_fully_claimed


def test_person_without_claims_owes_nothing() -> None:
    item = Item(uuid4(), 500)
    split = compute_split([item], [ANA, BEN], [(item.id, ANA)], 50, 50)
    assert split.shares[BEN] == Share(0, 0, 0)


def test_empty_bill() -> None:
    split = compute_split([], [], [], 0, 0)
    assert split.shares == {}
    assert split.unclaimed == Share(0, 0, 0)


def test_duplicate_claims_count_once() -> None:
    item = Item(uuid4(), 100)
    split = compute_split([item], [ANA], [(item.id, ANA), (item.id, ANA)], 0, 0)
    assert split.shares[ANA].items_cents == 100


@pytest.mark.parametrize(
    "kwargs",
    [
        {"participant_ids": [ANA, ANA]},
        {"claims": [(uuid4(), ANA)]},
        {"claims": [(UUID(int=1), uuid4())]},
        {"tax_cents": -1},
    ],
)
def test_rejects_invalid_input(kwargs: dict[str, object]) -> None:
    args: dict[str, object] = {
        "items": [Item(UUID(int=1), 100)],
        "participant_ids": [ANA],
        "claims": [],
        "tax_cents": 0,
        "tip_cents": 0,
    }
    args.update(kwargs)
    with pytest.raises(ValueError):
        compute_split(**args)  # type: ignore[arg-type]


@st.composite
def bills(draw: st.DrawFn) -> tuple[list[Item], list[UUID], list[tuple[UUID, UUID]], int, int]:
    people = [UUID(int=i) for i in range(draw(st.integers(0, 50)))]
    prices = draw(st.lists(st.integers(0, 100_000), max_size=200))
    items = [Item(UUID(int=10_000 + i), price) for i, price in enumerate(prices)]
    claims: list[tuple[UUID, UUID]] = []
    if people:
        for item in items:
            claimers = draw(st.sets(st.sampled_from(people), max_size=len(people)))
            claims.extend((item.id, person) for person in claimers)
    return items, people, claims, draw(st.integers(0, 50_000)), draw(st.integers(0, 50_000))


@given(bills())
def test_totals_always_add_up_to_the_bill(
    bill: tuple[list[Item], list[UUID], list[tuple[UUID, UUID]], int, int],
) -> None:
    items, people, claims, tax, tip = bill
    split = compute_split(items, people, claims, tax, tip)

    people_total = sum(share.total_cents for share in split.shares.values())
    assert (
        people_total + split.unclaimed.total_cents == sum(i.price_cents for i in items) + tax + tip
    )
    assert sum(s.tax_cents for s in split.shares.values()) + split.unclaimed.tax_cents == tax
    assert sum(s.tip_cents for s in split.shares.values()) + split.unclaimed.tip_cents == tip
    assert list(split.shares) == people
    assert all(
        s.items_cents >= 0 and s.tax_cents >= 0 and s.tip_cents >= 0
        for s in [*split.shares.values(), split.unclaimed]
    )


@given(bills())
def test_unclaimed_is_exactly_the_items_nobody_claimed(
    bill: tuple[list[Item], list[UUID], list[tuple[UUID, UUID]], int, int],
) -> None:
    items, people, claims, tax, tip = bill
    claimed_ids = {item_id for item_id, _ in claims}
    split = compute_split(items, people, claims, tax, tip)
    assert split.unclaimed.items_cents == sum(
        item.price_cents for item in items if item.id not in claimed_ids
    )
