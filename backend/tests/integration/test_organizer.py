from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import Bill, Claim, Item, Participant
from tests.integration.helpers import (
    CreatedBill,
    add_person,
    bearer,
    claim_url,
    create_bill,
    pick_name,
)


def patch(client: TestClient, bill: CreatedBill, **body: Any) -> Any:
    if "version" not in body:
        body["version"] = client.get(bill.url).json()["version"]
    return client.patch(bill.url, json=body, headers=bill.admin)


def count(session: Session, model: type[Any]) -> int:
    return session.scalar(select(func.count()).select_from(model)) or 0


# --- Editing ---------------------------------------------------------------------------


def test_edit_title_and_charges(client: TestClient) -> None:
    bill = create_bill(client)  # items 3000 + 1000, tax 400, tip 600, total 5000

    response = patch(client, bill, title="Saturday lunch", tip_cents=800, total_cents=5200)

    assert response.status_code == 200
    body = response.json()
    assert (body["title"], body["tip_cents"], body["total_cents"]) == ("Saturday lunch", 800, 5200)
    assert response.headers["etag"] == f'"{body["version"]}"'


def test_edit_items_keeps_claims_on_kept_items(client: TestClient, session: Session) -> None:
    bill = create_bill(client)
    pizza, beer = bill.item_ids
    ana = add_person(client, bill, "Ana")
    client.put(claim_url(bill, pizza, ana), headers=bill.admin)
    client.put(claim_url(bill, beer, ana), headers=bill.admin)

    # Fix the pizza's price, drop the beer, add a salad.
    response = patch(
        client,
        bill,
        items=[
            {"id": pizza, "name": "Pizza", "price_cents": 2800},
            {"name": "Salad", "price_cents": 1200},
        ],
    )

    assert response.status_code == 200
    items = response.json()["items"]
    assert [(i["name"], i["price_cents"], i["position"]) for i in items] == [
        ("Pizza", 2800, 0),
        ("Salad", 1200, 1),
    ]
    assert items[0]["id"] == pizza
    assert response.json()["claims"] == [{"item_id": pizza, "participant_id": ana}]
    assert count(session, Item) == 2
    assert count(session, Claim) == 1


def test_edit_that_does_not_add_up_changes_nothing(client: TestClient) -> None:
    bill = create_bill(client)
    before = client.get(bill.url).json()

    response = patch(client, bill, tax_cents=500)

    assert response.status_code == 422
    assert response.json()["type"] == "/problems/amounts-do-not-add-up"
    assert client.get(bill.url).json() == before


def test_stale_version_returns_409(client: TestClient) -> None:
    bill = create_bill(client)
    old_version = client.get(bill.url).json()["version"]
    add_person(client, bill, "Ana")  # someone else changes the bill

    response = patch(client, bill, version=old_version, title="Mine")

    assert response.status_code == 409
    assert response.json()["type"] == "/problems/version-conflict"


@pytest.mark.parametrize(
    "items",
    [
        [{"id": "00000000-0000-0000-0000-000000000000", "name": "Ghost", "price_cents": 4000}],
        "twice",
    ],
)
def test_invalid_item_ids_return_422(client: TestClient, items: Any) -> None:
    bill = create_bill(client)
    if items == "twice":
        items = [{"id": bill.item_ids[0], "name": "Pizza", "price_cents": 2000}] * 2

    response = patch(client, bill, items=items)

    assert response.status_code == 422
    assert response.json()["type"] == "/problems/invalid-edit"


def test_editing_needs_the_admin_token(client: TestClient) -> None:
    bill = create_bill(client)
    token = pick_name(client, bill, add_person(client, bill, "Ana"))
    body = {"version": client.get(bill.url).json()["version"], "title": "Hacked"}

    assert client.patch(bill.url, json=body).status_code == 401
    assert client.patch(bill.url, json=body, headers=bearer(token)).status_code == 403


def test_edit_rejects_unknown_fields(client: TestClient) -> None:
    bill = create_bill(client)
    # A client must not be able to set internal fields such as the admin token hash.
    forbidden_field = {"admin_token_hash": "attacker-chosen"}
    assert patch(client, bill, **forbidden_field).status_code == 422


# --- Payers ----------------------------------------------------------------------------


def test_payments_enable_settle_up(client: TestClient) -> None:
    bill = create_bill(client)
    pizza, beer = bill.item_ids
    ana = add_person(client, bill, "Ana")
    ben = add_person(client, bill, "Ben")
    client.put(claim_url(bill, pizza, ana), headers=bill.admin)
    client.put(claim_url(bill, beer, ben), headers=bill.admin)

    response = patch(client, bill, payments=[{"participant_id": ana, "paid_cents": 5000}])

    assert response.status_code == 200
    assert [p["paid_cents"] for p in response.json()["participants"]] == [5000, 0]
    split = client.get(f"{bill.url}/split").json()
    assert split["settle_up_ready"] is True
    # Ben: beer 1000 + tax 100 + tip 150.
    assert split["transfers"] == [
        {"from_participant_id": ben, "to_participant_id": ana, "amount_cents": 1250}
    ]


def test_payments_must_cover_the_total_or_be_cleared(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")

    partial = patch(client, bill, payments=[{"participant_id": ana, "paid_cents": 4999}])
    cleared = patch(client, bill, payments=[])

    assert partial.status_code == 422
    assert partial.json()["type"] == "/problems/payments-do-not-add-up"
    assert cleared.status_code == 200


def test_payments_are_checked_against_the_new_total(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")

    response = patch(
        client,
        bill,
        tip_cents=1000,
        total_cents=5400,
        payments=[{"participant_id": ana, "paid_cents": 5400}],
    )

    assert response.status_code == 200


def test_changing_the_total_clears_payments(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    patch(client, bill, payments=[{"participant_id": ana, "paid_cents": 5000}])

    response = patch(client, bill, tip_cents=1000, total_cents=5400)

    assert [p["paid_cents"] for p in response.json()["participants"]] == [0]


def test_other_edits_keep_payments(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    patch(client, bill, payments=[{"participant_id": ana, "paid_cents": 5000}])

    response = patch(client, bill, title="Renamed", status="locked")

    assert [p["paid_cents"] for p in response.json()["participants"]] == [5000]


def test_removing_the_payer_clears_payments(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    ben = add_person(client, bill, "Ben")
    patch(
        client,
        bill,
        payments=[
            {"participant_id": ana, "paid_cents": 3000},
            {"participant_id": ben, "paid_cents": 2000},
        ],
    )

    client.delete(f"{bill.url}/participants/{ana}", headers=bill.admin)

    assert [p["paid_cents"] for p in client.get(bill.url).json()["participants"]] == [0]


def test_payment_for_unknown_person_returns_422(client: TestClient) -> None:
    bill = create_bill(client)
    response = patch(
        client,
        bill,
        payments=[{"participant_id": "00000000-0000-0000-0000-000000000000", "paid_cents": 5000}],
    )
    assert response.status_code == 422


# --- Lock ------------------------------------------------------------------------------


def test_lock_blocks_claims_and_unlock_allows_them(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    url = claim_url(bill, bill.item_ids[0], ana)

    locked = patch(client, bill, status="locked")
    blocked = client.put(url, headers=bill.admin)
    unlocked = patch(client, bill, status="open")
    allowed = client.put(url, headers=bill.admin)

    assert locked.json()["status"] == "locked"
    assert blocked.status_code == 409
    assert unlocked.json()["status"] == "open"
    assert allowed.status_code == 204


def test_invalid_status_returns_422(client: TestClient) -> None:
    bill = create_bill(client)
    assert patch(client, bill, status="closed").status_code == 422


# --- Delete ----------------------------------------------------------------------------


def test_delete_removes_the_bill_and_everything_in_it(client: TestClient, session: Session) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    client.put(claim_url(bill, bill.item_ids[0], ana), headers=bill.admin)

    response = client.delete(bill.url, headers=bill.admin)

    assert response.status_code == 204
    assert client.get(bill.url).status_code == 404
    for model in (Bill, Item, Participant, Claim):
        assert count(session, model) == 0


def test_delete_needs_the_admin_token(client: TestClient) -> None:
    bill = create_bill(client)
    token = pick_name(client, bill, add_person(client, bill, "Ana"))

    assert client.delete(bill.url).status_code == 401
    assert client.delete(bill.url, headers=bearer(token)).status_code == 403
    assert client.get(bill.url).status_code == 200


def test_delete_unknown_bill_returns_404(client: TestClient) -> None:
    assert client.delete("/api/v1/bills/nope", headers=bearer("x")).status_code == 404


def test_expired_bill_can_still_be_deleted(client: TestClient, session: Session) -> None:
    bill = create_bill(client)
    session.execute(update(Bill).values(expires_at=datetime.now(UTC) - timedelta(days=1)))

    assert client.delete(bill.url, headers=bill.admin).status_code == 204
