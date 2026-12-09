"""Read a receipt photo into an editable draft (ARCHITECTURE.md sections 13 and 14).

The image lives only in memory for this request: it is checked, hashed, sent to the
extractor and dropped. Only what was read from it is cached, under the image's hash.
"""

import hashlib
import logging
import re
import time
from dataclasses import dataclass
from functools import lru_cache

import anthropic
from sqlalchemy.orm import Session

from app.ai.claude import ClaudeReceiptExtractor
from app.ai.fake import FakeReceiptExtractor
from app.ai.receipt import ExtractedReceipt, ExtractionError, ReceiptExtractor
from app.config import get_settings
from app.core.rate_limit import FixedWindowLimiter
from app.repositories import extraction_cache
from app.schemas.bill import MAX_AMOUNT_CENTS, MAX_ITEMS
from app.schemas.extraction import ExtractedItemOut, ExtractionOut
from app.services.errors import (
    ExtractionFailed,
    ImageTooLarge,
    NotAReceipt,
    TooManyExtractions,
    UnreadableImage,
    UnsupportedImageType,
)

logger = logging.getLogger(__name__)

__all__ = ["ExtractionLimits", "ReceiptExtractor", "extract_receipt", "get_extractor", "get_limits"]

MAX_IMAGE_BYTES = 10 * 1024 * 1024
# Types Claude accepts. The browser turns other photos (such as HEIC) into JPEG first.
ALLOWED_TYPES = ("image/jpeg", "image/png", "image/webp")
MAX_ITEM_NAME = 100


@dataclass(frozen=True)
class ExtractionLimits:
    per_client: FixedWindowLimiter  # each visitor, per hour
    daily: FixedWindowLimiter  # all real extractions together, per day (cost ceiling)


@lru_cache
def get_limits() -> ExtractionLimits:
    settings = get_settings()
    return ExtractionLimits(
        per_client=FixedWindowLimiter(settings.extraction_per_ip_per_hour, 3600),
        daily=FixedWindowLimiter(settings.extraction_daily_cap, 86400),
    )


@lru_cache
def get_extractor() -> ReceiptExtractor:
    settings = get_settings()
    if settings.ai_extractor == "fake":
        return FakeReceiptExtractor()
    key = settings.anthropic_api_key.get_secret_value() if settings.anthropic_api_key else ""
    # With no key here the SDK falls back to its own credential lookup.
    client = anthropic.Anthropic(api_key=key or None, timeout=30.0, max_retries=2)
    return ClaudeReceiptExtractor(client, settings.extraction_model)


def extract_receipt(
    session: Session,
    extractor: ReceiptExtractor,
    limits: ExtractionLimits,
    image: bytes,
    content_type: str | None,
    client_key: str,
) -> ExtractionOut:
    if (retry_after := limits.per_client.hit(client_key)) is not None:
        raise TooManyExtractions(
            "Too many receipts from this device. Try again later or type it in.", retry_after
        )
    media_type = _check_image(image, content_type)
    image_sha256 = hashlib.sha256(image).hexdigest()

    started = time.perf_counter()
    cached = extraction_cache.get(session, image_sha256)
    if cached is not None:
        receipt = ExtractedReceipt.model_validate(cached)
        logger.info("extraction cache=hit duration_ms=%d", _ms_since(started))
    else:
        if (retry_after := limits.daily.hit("all")) is not None:
            raise TooManyExtractions(
                "Receipt reading is paused for today. Please type the receipt in.", retry_after
            )
        try:
            extraction = extractor.extract(image, media_type)
        except ExtractionError as error:
            raise ExtractionFailed(
                "The receipt could not be read right now. Please type it in."
            ) from error
        receipt = extraction.receipt
        logger.info(
            "extraction cache=miss model=%s input_tokens=%d output_tokens=%d duration_ms=%d",
            extraction.model,
            extraction.input_tokens,
            extraction.output_tokens,
            _ms_since(started),
        )
        # Cache "not a receipt" too, so a retry of the same photo never pays twice.
        extraction_cache.put(session, image_sha256, receipt.model_dump())
        session.commit()

    return _to_draft(receipt)


def _check_image(image: bytes, content_type: str | None) -> str:
    if len(image) > MAX_IMAGE_BYTES:
        raise ImageTooLarge("The image is larger than 10 MB.")
    declared = (content_type or "").split(";")[0].strip().lower()
    if declared not in ALLOWED_TYPES:
        raise UnsupportedImageType("Send a JPEG, PNG or WebP image.")
    # Trust the bytes, not the header: the file must really be the type it claims.
    if _sniff(image) != declared:
        raise UnreadableImage(f"The file is not a readable {declared.removeprefix('image/')}.")
    return declared


def _sniff(image: bytes) -> str | None:
    if image.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if image.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if image[:4] == b"RIFF" and image[8:12] == b"WEBP":
        return "image/webp"
    return None


def _to_draft(receipt: ExtractedReceipt) -> ExtractionOut:
    """Check the AI's answer against the money rules. Bad values become blanks to review."""
    if not receipt.is_receipt:
        raise NotAReceipt("This does not look like a receipt. Try another photo or type it in.")

    items = []
    for item in receipt.items[:MAX_ITEMS]:
        name = item.name.strip()[:MAX_ITEM_NAME]
        if name and _valid_amount(item.price_cents) is not None:
            items.append(ExtractedItemOut(name=name, price_cents=item.price_cents))
    if not items:
        raise NotAReceipt("No items could be read. Try a clearer photo or type it in.")

    currency = (receipt.currency or "").strip().upper()
    return ExtractionOut(
        currency=currency if re.fullmatch(r"[A-Z]{3}", currency) else None,
        items=items,
        subtotal_cents=_valid_amount(receipt.subtotal_cents),
        tax_cents=_valid_amount(receipt.tax_cents),
        tip_cents=_valid_amount(receipt.tip_cents),
        total_cents=_valid_amount(receipt.total_cents),
    )


def _valid_amount(cents: int | None) -> int | None:
    return cents if cents is not None and 0 <= cents <= MAX_AMOUNT_CENTS else None


def _ms_since(started: float) -> int:
    return round((time.perf_counter() - started) * 1000)
