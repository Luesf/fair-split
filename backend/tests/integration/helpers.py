"""Shared helpers for integration tests."""

from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient


@dataclass(frozen=True)
class CreatedBill:
    share_token: str
    admin_token: str
    item_ids: list[str]

    @property
    def url(self) -> str:
        return f"/api/v1/bills/{self.share_token}"

    @property
    def admin(self) -> dict[str, str]:
        return bearer(self.admin_token)


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def create_bill(client: TestClient, **overrides: Any) -> CreatedBill:
    """Pizza 30.00 and beer 10.00, tax 4.00, tip 6.00: total 50.00."""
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
    response = client.post("/api/v1/bills", json=body, headers={"Idempotency-Key": str(uuid4())})
    assert response.status_code == 201, response.text
    data = response.json()
    return CreatedBill(
        data["share_token"], data["admin_token"], [item["id"] for item in data["bill"]["items"]]
    )


def add_person(client: TestClient, bill: CreatedBill, name: str) -> str:
    response = client.post(
        f"{bill.url}/participants", json={"display_name": name}, headers=bill.admin
    )
    assert response.status_code == 201, response.text
    participant_id: str = response.json()["id"]
    return participant_id


def pick_name(client: TestClient, bill: CreatedBill, participant_id: str) -> str:
    response = client.post(f"{bill.url}/participants/{participant_id}/select")
    assert response.status_code == 200, response.text
    token: str = response.json()["participant_token"]
    return token


def claim_url(bill: CreatedBill, item_id: str, participant_id: str) -> str:
    return f"{bill.url}/items/{item_id}/claims/{participant_id}"
