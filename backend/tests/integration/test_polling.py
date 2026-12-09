"""Polling with ETag and 304 Not Modified (ADR 0005)."""

import pytest
from fastapi.testclient import TestClient

from tests.integration.helpers import add_person, claim_url, create_bill


@pytest.mark.parametrize("suffix", ["", "/split"])
def test_get_returns_etag_and_revalidation_headers(client: TestClient, suffix: str) -> None:
    bill = create_bill(client)

    response = client.get(f"{bill.url}{suffix}")

    assert response.status_code == 200
    assert response.headers["etag"] == f'"{response.json()["version"]}"'
    assert response.headers["cache-control"] == "private, no-cache"


@pytest.mark.parametrize("suffix", ["", "/split"])
def test_unchanged_bill_returns_304_without_body(client: TestClient, suffix: str) -> None:
    bill = create_bill(client)
    etag = client.get(f"{bill.url}{suffix}").headers["etag"]

    response = client.get(f"{bill.url}{suffix}", headers={"If-None-Match": etag})

    assert response.status_code == 304
    assert response.content == b""
    assert response.headers["etag"] == etag


@pytest.mark.parametrize("suffix", ["", "/split"])
def test_changed_bill_returns_200_with_new_etag(client: TestClient, suffix: str) -> None:
    bill = create_bill(client)
    old_etag = client.get(f"{bill.url}{suffix}").headers["etag"]
    ana = add_person(client, bill, "Ana")
    client.put(claim_url(bill, bill.item_ids[0], ana), headers=bill.admin)

    response = client.get(f"{bill.url}{suffix}", headers={"If-None-Match": old_etag})

    assert response.status_code == 200
    assert response.headers["etag"] != old_etag


def test_repeated_claim_keeps_the_etag(client: TestClient) -> None:
    bill = create_bill(client)
    ana = add_person(client, bill, "Ana")
    client.put(claim_url(bill, bill.item_ids[0], ana), headers=bill.admin)
    etag = client.get(bill.url).headers["etag"]

    client.put(claim_url(bill, bill.item_ids[0], ana), headers=bill.admin)

    assert client.get(bill.url, headers={"If-None-Match": etag}).status_code == 304


def test_errors_are_not_hidden_by_if_none_match(client: TestClient) -> None:
    response = client.get("/api/v1/bills/nope", headers={"If-None-Match": "*"})

    assert response.status_code == 404
