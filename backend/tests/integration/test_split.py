from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Bill, Participant
from tests.integration.helpers import add_person, claim_url, create_bill


def amounts(entry: dict[str, Any]) -> tuple[int, int, int, int]:
    return entry["items_cents"], entry["tax_cents"], entry["tip_cents"], entry["total_cents"]


def test_split_with_shared_item_and_unclaimed_item(client: TestClient) -> None:
    bill = create_bill(client)  # pizza 3000, beer 1000, tax 400, tip 600
    pizza, beer = bill.item_ids
    ana = add_person(client, bill, "Ana")
    ben = add_person(client, bill, "Ben")
    client.put(claim_url(bill, pizza, ana), headers=bill.admin)
    client.put(claim_url(bill, pizza, ben), headers=bill.admin)

    split = client.get(f"{bill.url}/split").json()

    assert split["currency"] == "USD"
    assert [amounts(p) for p in split["people"]] == [(1500, 150, 225, 1875), (1500, 150, 225, 1875)]
    assert amounts(split["unclaimed"]) == (1000, 100, 150, 1250)
    assert split["is_fully_claimed"] is False
    assert split["settle_up_ready"] is False
    assert split["transfers"] == []
    assert beer  # still unclaimed


def test_totals_add_up_to_the_cent(client: TestClient) -> None:
    bill = create_bill(
        client,
        items=[{"name": "Shared plate", "price_cents": 1000}],
        subtotal_cents=1000,
        tax_cents=101,
        tip_cents=0,
        total_cents=1101,
    )
    people = [add_person(client, bill, name) for name in ("Ana", "Ben", "Cam")]
    for person in people:
        client.put(claim_url(bill, bill.item_ids[0], person), headers=bill.admin)

    split = client.get(f"{bill.url}/split").json()

    assert [p["items_cents"] for p in split["people"]] == [334, 333, 333]
    assert [p["tax_cents"] for p in split["people"]] == [34, 34, 33]
    assert sum(p["total_cents"] for p in split["people"]) == 1101


def test_settle_up_when_everything_is_claimed_and_paid(
    client: TestClient, session: Session
) -> None:
    bill = create_bill(client)
    pizza, beer = bill.item_ids
    ana = add_person(client, bill, "Ana")
    ben = add_person(client, bill, "Ben")
    client.put(claim_url(bill, pizza, ana), headers=bill.admin)
    client.put(claim_url(bill, pizza, ben), headers=bill.admin)
    client.put(claim_url(bill, beer, ben), headers=bill.admin)
    # Ana paid the whole bill. Recording payers through the API comes in build step 7.
    session.execute(
        update(Participant).where(Participant.display_name == "Ana").values(paid_cents=5000)
    )

    split = client.get(f"{bill.url}/split").json()

    assert split["is_fully_claimed"] is True
    assert split["settle_up_ready"] is True
    # Ben owes 1500 + 1000 items, 250 tax, 375 tip.
    assert split["transfers"] == [
        {"from_participant_id": ben, "to_participant_id": ana, "amount_cents": 3125}
    ]


def test_no_transfers_until_payments_are_recorded(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    for item_id in bill.item_ids:
        client.put(claim_url(bill, item_id, ana), headers=bill.admin)

    split = client.get(f"{bill.url}/split").json()

    assert split["is_fully_claimed"] is True
    assert split["settle_up_ready"] is False
    assert split["transfers"] == []


def test_bill_without_people_is_all_unclaimed(client: TestClient) -> None:
    bill = create_bill(client)

    split = client.get(f"{bill.url}/split").json()

    assert split["people"] == []
    assert amounts(split["unclaimed"]) == (4000, 400, 600, 5000)


def test_split_of_unknown_or_expired_bill(client: TestClient, session: Session) -> None:
    assert client.get("/api/v1/bills/nope/split").status_code == 404

    bill = create_bill(client)
    session.execute(update(Bill).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    assert client.get(f"{bill.url}/split").status_code == 410
