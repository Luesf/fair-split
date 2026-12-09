"""The only code that calls the Claude API (ARCHITECTURE.md section 13)."""

import base64
import logging
from typing import Literal

import anthropic
from anthropic.types import ImageBlockParam, TextBlockParam, UserMessageParam
from pydantic import ValidationError

from app.ai.receipt import ExtractedReceipt, Extraction, ExtractionError

logger = logging.getLogger(__name__)

# Fixed text, so every request is the same apart from the image.
INSTRUCTIONS = """\
Read this restaurant receipt and return its contents.
- One entry per line item, in printed order. If a line shows a quantity, use the line total.
- Amounts are integers in the smallest currency unit: $12.50 is 1250.
- Use null for a subtotal, tax, tip or total that is not printed. Do not calculate them.
- Leave out discounts, payments, change and card details.
- If the image is not a receipt, set is_receipt to false and return no items."""


ImageMediaType = Literal["image/jpeg", "image/png", "image/webp"]
_MEDIA_TYPES: dict[str, ImageMediaType] = {
    "image/jpeg": "image/jpeg",
    "image/png": "image/png",
    "image/webp": "image/webp",
}


class ClaudeReceiptExtractor:
    def __init__(self, client: anthropic.Anthropic, model: str) -> None:
        self._client = client
        self._model = model

    def extract(self, image: bytes, media_type: str) -> Extraction:
        media = _MEDIA_TYPES.get(media_type)
        if media is None:
            raise ExtractionError(f"Unsupported image type {media_type}.")
        image_block: ImageBlockParam = {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": media,
                "data": base64.standard_b64encode(image).decode("ascii"),
            },
        }
        text_block: TextBlockParam = {"type": "text", "text": INSTRUCTIONS}
        message: UserMessageParam = {"role": "user", "content": [image_block, text_block]}
        try:
            response = self._client.messages.parse(
                model=self._model,
                max_tokens=16000,
                # Reading a receipt is a simple task, so low effort keeps it fast and cheap.
                output_config={"effort": "low"},
                output_format=ExtractedReceipt,
                messages=[message],
            )
        except (anthropic.APIError, ValidationError) as error:
            # Timeouts, connection errors and error statuses (after the SDK's own retries),
            # or JSON that does not fit the schema.
            logger.warning("Claude extraction failed: %s", type(error).__name__)
            raise ExtractionError("The AI service did not answer.") from error

        if response.stop_reason != "end_turn" or response.parsed_output is None:
            # refusal, max_tokens, or output that did not match the schema.
            logger.warning("Claude extraction unusable: stop_reason=%s", response.stop_reason)
            raise ExtractionError("The AI could not read this receipt.")

        return Extraction(
            receipt=response.parsed_output,
            model=response.model,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )
