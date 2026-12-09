from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.ai.fake import FAILURE_MARKER, NOT_A_RECEIPT_MARKER, FakeReceiptExtractor
from app.ai.receipt import ExtractedItem, ExtractedReceipt, Extraction
from app.core.rate_limit import FixedWindowLimiter
from app.main import app
from app.services.extraction import ExtractionLimits, get_extractor, get_limits

URL = "/api/v1/extractions"
JPEG = b"\xff\xd8\xff\xe0" + b"photo-1"
PNG = b"\x89PNG\r\n\x1a\n" + b"photo-2"
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"photo-3"


@pytest.fixture
def fake() -> Iterator[FakeReceiptExtractor]:
    extractor = FakeReceiptExtractor()
    app.dependency_overrides[get_extractor] = lambda: extractor
    yield extractor


def use_limits(per_client: int = 100, daily: int = 100) -> None:
    limits = ExtractionLimits(
        per_client=FixedWindowLimiter(per_client, 3600), daily=FixedWindowLimiter(daily, 86400)
    )
    app.dependency_overrides[get_limits] = lambda: limits


@pytest.fixture(autouse=True)
def generous_limits(client: TestClient) -> None:
    use_limits()


def upload(client: TestClient, image: bytes, content_type: str = "image/jpeg") -> Any:
    return client.post(URL, content=image, headers={"Content-Type": content_type})


@pytest.mark.parametrize(
    ("image", "content_type"), [(JPEG, "image/jpeg"), (PNG, "image/png"), (WEBP, "image/webp")]
)
def test_returns_a_draft_receipt(
    client: TestClient, fake: FakeReceiptExtractor, image: bytes, content_type: str
) -> None:
    response = upload(client, image, content_type)

    assert response.status_code == 200
    body = response.json()
    assert body["currency"] == "USD"
    assert [i["price_cents"] for i in body["items"]] == [1800, 1200, 500]
    assert (body["subtotal_cents"], body["tip_cents"], body["total_cents"]) == (3500, None, 3815)


def test_the_same_photo_is_read_only_once(client: TestClient, fake: FakeReceiptExtractor) -> None:
    first = upload(client, JPEG)
    second = upload(client, JPEG)

    assert first.json() == second.json()
    assert fake.calls == 1


def test_not_a_receipt_returns_422_and_is_cached(
    client: TestClient, fake: FakeReceiptExtractor
) -> None:
    image = JPEG + NOT_A_RECEIPT_MARKER

    assert upload(client, image).json()["type"] == "/problems/not-a-receipt"
    assert upload(client, image).status_code == 422
    assert fake.calls == 1


def test_ai_failure_returns_502_and_is_not_cached(
    client: TestClient, fake: FakeReceiptExtractor
) -> None:
    image = JPEG + FAILURE_MARKER

    response = upload(client, image)
    upload(client, image)

    assert response.status_code == 502
    assert response.json()["type"] == "/problems/extraction-failed"
    assert fake.calls == 2


@pytest.mark.parametrize("content_type", ["image/heic", "text/plain", "image/gif"])
def test_unsupported_type_returns_415(
    client: TestClient, fake: FakeReceiptExtractor, content_type: str
) -> None:
    assert upload(client, JPEG, content_type).status_code == 415
    assert fake.calls == 0


def test_missing_content_type_returns_415(client: TestClient, fake: FakeReceiptExtractor) -> None:
    assert client.post(URL, content=JPEG).status_code == 415


def test_bytes_that_do_not_match_the_type_return_400(
    client: TestClient, fake: FakeReceiptExtractor
) -> None:
    response = upload(client, PNG, "image/jpeg")

    assert response.status_code == 400
    assert response.json()["type"] == "/problems/unreadable-image"
    assert fake.calls == 0


def test_image_over_10_mb_returns_413(client: TestClient, fake: FakeReceiptExtractor) -> None:
    image = JPEG + b"\x00" * (10 * 1024 * 1024)

    assert upload(client, image).status_code == 413
    assert fake.calls == 0


def test_per_client_limit_returns_429_with_retry_after(
    client: TestClient, fake: FakeReceiptExtractor
) -> None:
    use_limits(per_client=2)
    upload(client, JPEG)
    upload(client, PNG, "image/png")

    response = upload(client, WEBP, "image/webp")

    assert response.status_code == 429
    assert response.json()["type"] == "/problems/too-many-extractions"
    assert 0 < int(response.headers["retry-after"]) <= 3600


def test_daily_cap_counts_only_real_extractions(
    client: TestClient, fake: FakeReceiptExtractor
) -> None:
    use_limits(daily=1)
    upload(client, JPEG)

    cached = upload(client, JPEG)
    new_photo = upload(client, PNG, "image/png")

    assert cached.status_code == 200
    assert new_photo.status_code == 429
    assert fake.calls == 1


class FixedExtractor:
    def __init__(self, receipt: ExtractedReceipt) -> None:
        self.receipt = receipt

    def extract(self, image: bytes, media_type: str) -> Extraction:
        return Extraction(receipt=self.receipt, model="test", input_tokens=0, output_tokens=0)


def test_bad_values_from_the_ai_become_blanks_to_review(client: TestClient) -> None:
    receipt = ExtractedReceipt(
        is_receipt=True,
        currency="usd ",
        items=[
            ExtractedItem(name="  Tacos  ", price_cents=1200),
            ExtractedItem(name="Discount", price_cents=-300),
            ExtractedItem(name="   ", price_cents=100),
            ExtractedItem(name="x" * 150, price_cents=99_999_999_999),
            ExtractedItem(name="y" * 150, price_cents=500),
        ],
        subtotal_cents=-1,
        tax_cents=10**12,
        tip_cents=0,
        total_cents=1700,
    )
    app.dependency_overrides[get_extractor] = lambda: FixedExtractor(receipt)

    body = upload(client, JPEG).json()

    assert body["currency"] == "USD"
    assert body["items"] == [
        {"name": "Tacos", "price_cents": 1200},
        {"name": "y" * 100, "price_cents": 500},
    ]
    assert (body["subtotal_cents"], body["tax_cents"], body["tip_cents"]) == (None, None, 0)


def test_receipt_with_no_readable_items_returns_422(client: TestClient) -> None:
    receipt = ExtractedReceipt(
        is_receipt=True,
        currency="USD",
        items=[ExtractedItem(name="", price_cents=100)],
        subtotal_cents=None,
        tax_cents=None,
        tip_cents=None,
        total_cents=None,
    )
    app.dependency_overrides[get_extractor] = lambda: FixedExtractor(receipt)

    assert upload(client, JPEG).status_code == 422
