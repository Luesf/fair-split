from fastapi.testclient import TestClient

from tests.integration.helpers import (
    add_person,
    bearer,
    claim_url,
    create_bill,
    pick_name,
)


def test_organizer_adds_people_in_order(client: TestClient) -> None:
    bill = create_bill(client)

    response = client.post(
        f"{bill.url}/participants", json={"display_name": "  Ana "}, headers=bill.admin
    )
    add_person(client, bill, "Ben")

    assert response.status_code == 201
    assert response.json()["display_name"] == "Ana"
    people = client.get(bill.url).json()["participants"]
    assert [
        (p["display_name"], p["position"], p["is_picked"], p["paid_cents"]) for p in people
    ] == [
        ("Ana", 0, False, 0),
        ("Ben", 1, False, 0),
    ]


def test_adding_people_needs_the_admin_token(client: TestClient) -> None:
    bill = create_bill(client)
    ana_token = pick_name(client, bill, add_person(client, bill, "Ana"))
    url = f"{bill.url}/participants"

    no_token = client.post(url, json={"display_name": "Ben"})
    bad_token = client.post(url, json={"display_name": "Ben"}, headers=bearer("not-a-token"))
    participant_token = client.post(url, json={"display_name": "Ben"}, headers=bearer(ana_token))

    assert no_token.status_code == 401
    assert no_token.headers["www-authenticate"] == "Bearer"
    assert bad_token.status_code == 401
    assert participant_token.status_code == 403


def test_admin_token_of_another_bill_is_rejected(client: TestClient) -> None:
    bill, other = create_bill(client), create_bill(client)

    response = client.post(
        f"{bill.url}/participants", json={"display_name": "Ana"}, headers=other.admin
    )

    assert response.status_code == 401


def test_names_are_unique_regardless_of_case(client: TestClient) -> None:
    bill = create_bill(client)
    add_person(client, bill, "Ana")

    response = client.post(
        f"{bill.url}/participants", json={"display_name": "ANA"}, headers=bill.admin
    )

    assert response.status_code == 409
    assert response.json()["type"] == "/problems/name-taken"


def test_at_most_50_people(client: TestClient) -> None:
    bill = create_bill(client)
    for i in range(50):
        add_person(client, bill, f"Person {i}")

    response = client.post(
        f"{bill.url}/participants", json={"display_name": "One too many"}, headers=bill.admin
    )

    assert response.status_code == 422
    assert response.json()["type"] == "/problems/too-many-participants"


def test_invalid_names_are_rejected(client: TestClient) -> None:
    bill = create_bill(client)
    for name in ["", "   ", "x" * 41]:
        response = client.post(
            f"{bill.url}/participants", json={"display_name": name}, headers=bill.admin
        )
        assert response.status_code == 422


def test_unknown_bill_returns_404(client: TestClient) -> None:
    response = client.post("/api/v1/bills/nope/participants", json={"display_name": "Ana"})
    assert response.status_code == 404


# --- Picking a name -------------------------------------------------------------------


def test_picking_a_free_name_returns_a_token_once(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")

    first = client.post(f"{bill.url}/participants/{ana}/select")
    second = client.post(f"{bill.url}/participants/{ana}/select")

    assert first.status_code == 200
    assert first.json()["participant"]["is_picked"] is True
    assert len(first.json()["participant_token"]) >= 22
    assert second.status_code == 409
    assert second.json()["type"] == "/problems/name-already-picked"


def test_picking_an_unknown_person_returns_404(client: TestClient) -> None:
    bill = create_bill(client)
    response = client.post(f"{bill.url}/participants/00000000-0000-0000-0000-000000000000/select")
    assert response.status_code == 404


# --- Renaming, releasing, removing ----------------------------------------------------


def test_rename(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "ana")
    add_person(client, bill, "Ben")

    fix_case = client.patch(
        f"{bill.url}/participants/{ana}", json={"display_name": "Ana"}, headers=bill.admin
    )
    clash = client.patch(
        f"{bill.url}/participants/{ana}", json={"display_name": "ben"}, headers=bill.admin
    )

    assert fix_case.status_code == 200
    assert fix_case.json()["display_name"] == "Ana"
    assert clash.status_code == 409


def test_release_lets_someone_else_pick_the_name(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    old_token = pick_name(client, bill, ana)

    released = client.patch(
        f"{bill.url}/participants/{ana}", json={"release": True}, headers=bill.admin
    )
    old_token_claim = client.put(claim_url(bill, bill.item_ids[0], ana), headers=bearer(old_token))
    picked_again = client.post(f"{bill.url}/participants/{ana}/select")

    assert released.status_code == 200
    assert released.json()["is_picked"] is False
    assert old_token_claim.status_code == 401
    assert picked_again.status_code == 200


def test_update_needs_a_change(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")

    response = client.patch(f"{bill.url}/participants/{ana}", json={}, headers=bill.admin)

    assert response.status_code == 422


def test_update_and_remove_unknown_person_return_404(client: TestClient) -> None:
    bill = create_bill(client)
    url = f"{bill.url}/participants/00000000-0000-0000-0000-000000000000"

    assert client.patch(url, json={"release": True}, headers=bill.admin).status_code == 404
    assert client.delete(url, headers=bill.admin).status_code == 404


def test_remove_person_and_their_claims(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    ben = add_person(client, bill, "Ben")
    client.put(claim_url(bill, bill.item_ids[0], ana), headers=bill.admin)
    client.put(claim_url(bill, bill.item_ids[0], ben), headers=bill.admin)

    response = client.delete(f"{bill.url}/participants/{ana}", headers=bill.admin)

    assert response.status_code == 204
    state = client.get(bill.url).json()
    assert [p["display_name"] for p in state["participants"]] == ["Ben"]
    assert state["claims"] == [{"item_id": bill.item_ids[0], "participant_id": ben}]


def test_remove_needs_the_admin_token(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    token = pick_name(client, bill, ana)

    assert client.delete(f"{bill.url}/participants/{ana}").status_code == 401
    assert client.delete(f"{bill.url}/participants/{ana}", headers=bearer(token)).status_code == 403
