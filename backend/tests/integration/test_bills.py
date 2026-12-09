from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.tokens import hash_token
from app.main import app
from app.models import Bill, IdempotencyKey

KEY = {"Idempotency-Key": "key-1"}


def bill_body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "title": "Friday dinner",
        "currency": "USD",
        "items": [
            {"name": "Pizza", "price_cents": 3000},
            {"name": "Beer", "price_cents": 1000},
        ],
        "subtotal_cents": 4000,
        "tax_cents": 400,
        "tip_cents": 600,
        "total_cents": 5000,
    }
    body.update(overrides)
    return body


def bill_count(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(Bill)) or 0


def assert_problem(response: Any, status: int) -> dict[str, Any]:
    assert response.status_code == status
    assert response.headers["content-type"] == "application/problem+json"
    body: dict[str, Any] = response.json()
    assert body["status"] == status
    assert body["request_id"] == response.headers["x-request-id"]
    return body


# --- POST /api/v1/bills ---------------------------------------------------------------


def test_create_bill_returns_201_with_tokens_and_location(client: TestClient) -> None:
    response = client.post("/api/v1/bills", json=bill_body(), headers=KEY)

    assert response.status_code == 201
    body = response.json()
    assert response.headers["location"] == f"/api/v1/bills/{body['share_token']}"
    assert body["admin_token"] != body["share_token"]
    bill = body["bill"]
    assert bill["status"] == "open"
    assert bill["version"] == 1
    assert [(i["name"], i["price_cents"], i["position"]) for i in bill["items"]] == [
        ("Pizza", 3000, 0),
        ("Beer", 1000, 1),
    ]


def test_admin_token_is_stored_only_as_a_hash(client: TestClient, session: Session) -> None:
    body = client.post("/api/v1/bills", json=bill_body(), headers=KEY).json()

    bill = session.scalars(select(Bill)).one()
    assert bill.admin_token_hash == hash_token(body["admin_token"])
    assert body["admin_token"] not in bill.admin_token_hash


def test_bill_expires_after_30_days(client: TestClient) -> None:
    bill = client.post("/api/v1/bills", json=bill_body(), headers=KEY).json()["bill"]

    created = datetime.fromisoformat(bill["created_at"])
    assert datetime.fromisoformat(bill["expires_at"]) - created == timedelta(days=30)


def test_amounts_that_do_not_add_up_return_422(client: TestClient, session: Session) -> None:
    response = client.post("/api/v1/bills", json=bill_body(total_cents=4999), headers=KEY)

    body = assert_problem(response, 422)
    assert body["type"] == "/problems/amounts-do-not-add-up"
    assert "-1 cents" in body["detail"]
    assert bill_count(session) == 0


@pytest.mark.parametrize(
    "overrides",
    [
        {"items": [{"name": "Pizza", "price_cents": 30.5}]},  # floats are never money
        {"items": [{"name": "Pizza", "price_cents": "3000"}]},  # no silent conversion
        {"items": [{"name": "Pizza", "price_cents": -1}]},
        {"items": [{"name": "  ", "price_cents": 100}]},
        {"items": []},
        {"items": [{"name": "x", "price_cents": 0}] * 201},
        {"currency": "usd"},
        {"title": ""},
        {"tip_cents": 10_000_000_000},
        {"admin_token_hash": "attacker-chosen"},  # unknown fields are rejected
    ],
)
def test_invalid_input_returns_422_validation_problem(
    client: TestClient, overrides: dict[str, Any]
) -> None:
    response = client.post("/api/v1/bills", json=bill_body(**overrides), headers=KEY)

    body = assert_problem(response, 422)
    assert body["type"] == "/problems/validation-error"
    assert body["errors"]
    assert all("input" not in error for error in body["errors"])


def test_missing_idempotency_key_returns_422(client: TestClient) -> None:
    response = client.post("/api/v1/bills", json=bill_body())

    body = assert_problem(response, 422)
    assert ["header", "Idempotency-Key"] in [error["location"] for error in body["errors"]]


def test_retry_with_same_key_returns_first_response(client: TestClient, session: Session) -> None:
    first = client.post("/api/v1/bills", json=bill_body(), headers=KEY)
    retry = client.post("/api/v1/bills", json=bill_body(), headers=KEY)

    assert retry.status_code == 201
    assert retry.json() == first.json()
    assert bill_count(session) == 1


def test_same_key_with_different_body_returns_409(client: TestClient, session: Session) -> None:
    client.post("/api/v1/bills", json=bill_body(), headers=KEY)
    response = client.post("/api/v1/bills", json=bill_body(title="Other"), headers=KEY)

    body = assert_problem(response, 409)
    assert body["type"] == "/problems/idempotency-key-reused"
    assert bill_count(session) == 1


def test_expired_idempotency_key_creates_a_new_bill(client: TestClient, session: Session) -> None:
    first = client.post("/api/v1/bills", json=bill_body(), headers=KEY).json()
    session.execute(
        update(IdempotencyKey).values(created_at=datetime.now(UTC) - timedelta(hours=25))
    )

    second = client.post("/api/v1/bills", json=bill_body(), headers=KEY).json()

    assert second["share_token"] != first["share_token"]
    assert bill_count(session) == 2


# --- GET /api/v1/bills/{share_token} ----------------------------------------------------


def test_get_bill_returns_only_public_fields(client: TestClient) -> None:
    created = client.post("/api/v1/bills", json=bill_body(), headers=KEY).json()

    response = client.get(f"/api/v1/bills/{created['share_token']}")

    assert response.status_code == 200
    body = response.json()
    assert body == created["bill"]
    assert "admin_token_hash" not in body
    assert "id" not in body


def test_get_unknown_bill_returns_404(client: TestClient) -> None:
    body = assert_problem(client.get("/api/v1/bills/does-not-exist"), 404)
    assert body["type"] == "/problems/bill-not-found"


def test_get_expired_bill_returns_410(client: TestClient, session: Session) -> None:
    share_token = client.post("/api/v1/bills", json=bill_body(), headers=KEY).json()["share_token"]
    session.execute(update(Bill).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))

    body = assert_problem(client.get(f"/api/v1/bills/{share_token}"), 410)
    assert body["type"] == "/problems/bill-expired"


# --- Cross-cutting: request IDs and error format ------------------------------------------


def test_valid_request_id_is_echoed(client: TestClient) -> None:
    response = client.get("/api/v1/bills/nope", headers={"X-Request-ID": "abc-123"})

    assert response.headers["x-request-id"] == "abc-123"
    assert response.json()["request_id"] == "abc-123"


def test_unsafe_request_id_is_replaced(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "bad id\twith spaces"})

    assert response.headers["x-request-id"] != "bad id\twith spaces"
    assert len(response.headers["x-request-id"]) == 32


def test_unknown_route_returns_problem(client: TestClient) -> None:
    assert_problem(client.get("/api/v1/nothing-here"), 404)


def test_unexpected_error_returns_500_problem_without_details() -> None:
    def broken_session() -> Iterator[Session]:
        raise RuntimeError("secret internal detail")
        yield  # pragma: no cover

    app.dependency_overrides[get_session] = broken_session
    try:
        response = TestClient(app, raise_server_exceptions=False).get("/health")
    finally:
        app.dependency_overrides.clear()

    body = assert_problem(response, 500)
    assert "secret" not in response.text
    assert body["request_id"]
