from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Bill
from tests.integration.helpers import add_person, bearer, claim_url, create_bill, pick_name

UNKNOWN = "00000000-0000-0000-0000-000000000000"


def version(client: TestClient, url: str) -> int:
    value: int = client.get(url).json()["version"]
    return value


def test_person_claims_and_unclaims_for_themselves(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    token = pick_name(client, bill, ana)
    url = claim_url(bill, bill.item_ids[0], ana)

    claimed = client.put(url, headers=bearer(token))
    after_claim = client.get(bill.url).json()["claims"]
    unclaimed = client.delete(url, headers=bearer(token))

    assert claimed.status_code == 204
    assert after_claim == [{"item_id": bill.item_ids[0], "participant_id": ana}]
    assert unclaimed.status_code == 204
    assert client.get(bill.url).json()["claims"] == []


def test_repeating_a_claim_changes_nothing(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    url = claim_url(bill, bill.item_ids[0], ana)

    client.put(url, headers=bill.admin)
    version_after_first = version(client, bill.url)
    second_put = client.put(url, headers=bill.admin)
    client.delete(url, headers=bill.admin)
    version_after_unclaim = version(client, bill.url)
    second_delete = client.delete(url, headers=bill.admin)

    assert second_put.status_code == 204
    assert second_delete.status_code == 204
    assert version(client, bill.url) == version_after_unclaim == version_after_first + 1
    assert len(client.get(bill.url).json()["claims"]) == 0


def test_every_change_increases_the_version(client: TestClient) -> None:
    bill = create_bill(client)
    v0 = version(client, bill.url)
    ana = add_person(client, bill, "Ana")
    v1 = version(client, bill.url)
    pick_name(client, bill, ana)
    v2 = version(client, bill.url)
    client.put(claim_url(bill, bill.item_ids[0], ana), headers=bill.admin)
    v3 = version(client, bill.url)

    assert v0 < v1 < v2 < v3


def test_organizer_assigns_items_to_anyone(client: TestClient) -> None:
    bill = create_bill(client)
    no_phone = add_person(client, bill, "Grandpa")

    response = client.put(claim_url(bill, bill.item_ids[1], no_phone), headers=bill.admin)

    assert response.status_code == 204


def test_person_cannot_claim_for_someone_else(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    ben = add_person(client, bill, "Ben")
    ana_token = pick_name(client, bill, ana)

    for method in (client.put, client.delete):
        response = method(claim_url(bill, bill.item_ids[0], ben), headers=bearer(ana_token))
        assert response.status_code == 403


def test_claiming_needs_a_token(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    url = claim_url(bill, bill.item_ids[0], ana)

    assert client.put(url).status_code == 401
    assert client.put(url, headers=bearer("made-up")).status_code == 401


def test_unknown_item_or_person_returns_404(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")

    unknown_item = client.put(claim_url(bill, UNKNOWN, ana), headers=bill.admin)
    unknown_person = client.put(claim_url(bill, bill.item_ids[0], UNKNOWN), headers=bill.admin)

    assert unknown_item.json()["type"] == "/problems/item-not-found"
    assert unknown_person.json()["type"] == "/problems/participant-not-found"


def test_item_of_another_bill_returns_404(client: TestClient) -> None:
    bill, other = create_bill(client), create_bill(client)
    ana = add_person(client, bill, "Ana")

    response = client.put(claim_url(bill, other.item_ids[0], ana), headers=bill.admin)

    assert response.status_code == 404


def test_locked_bill_rejects_claims(client: TestClient, session: Session) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    session.execute(update(Bill).values(status="locked"))

    response = client.put(claim_url(bill, bill.item_ids[0], ana), headers=bill.admin)

    assert response.status_code == 409
    assert response.json()["type"] == "/problems/bill-locked"


def test_expired_bill_rejects_claims(client: TestClient, session: Session) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    session.execute(update(Bill).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))

    response = client.put(claim_url(bill, bill.item_ids[0], ana), headers=bill.admin)

    assert response.status_code == 410
