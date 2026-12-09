"""The Claude extractor with a stand-in client: no network, no API key (CLAUDE.md)."""

from types import SimpleNamespace
from typing import Any

import anthropic
import httpx2
import pytest
from pydantic import ValidationError

from app.ai.claude import ClaudeReceiptExtractor
from app.ai.fake import SAMPLE_RECEIPT
from app.ai.receipt import ExtractedReceipt, ExtractionError


class StubMessages:
    def __init__(self, result: Any) -> None:
        self.result = result
        self.kwargs: dict[str, Any] = {}

    def parse(self, **kwargs: Any) -> Any:
        self.kwargs = kwargs
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def extractor_returning(result: Any) -> tuple[ClaudeReceiptExtractor, StubMessages]:
    messages = StubMessages(result)
    client: Any = SimpleNamespace(messages=messages)
    return ClaudeReceiptExtractor(client, "claude-haiku-5-5"), messages


def response(stop_reason: str = "end_turn", parsed: Any = SAMPLE_RECEIPT) -> Any:
    return SimpleNamespace(
        stop_reason=stop_reason,
        parsed_output=parsed,
        model="claude-haiku-5-5",
        usage=SimpleNamespace(input_tokens=1500, output_tokens=200),
    )


def test_sends_the_image_and_returns_the_receipt_with_usage() -> None:
    extractor, messages = extractor_returning(response())

    extraction = extractor.extract(b"\xff\xd8\xffimage", "image/jpeg")

    assert extraction.receipt == SAMPLE_RECEIPT
    assert (extraction.input_tokens, extraction.output_tokens) == (1500, 200)
    assert messages.kwargs["model"] == "claude-haiku-5-5"
    assert messages.kwargs["output_config"] == {"effort": "low"}
    image_block = messages.kwargs["messages"][0]["content"][0]
    assert image_block["source"]["media_type"] == "image/jpeg"
    assert image_block["source"]["data"] == "/9j/aW1hZ2U="


@pytest.mark.parametrize(
    "result",
    [
        response(stop_reason="refusal", parsed=None),
        response(stop_reason="max_tokens", parsed=None),
        response(parsed=None),
    ],
)
def test_unusable_answers_raise(result: Any) -> None:
    extractor, _ = extractor_returning(result)
    with pytest.raises(ExtractionError):
        extractor.extract(b"x", "image/png")


def invalid_output() -> Exception:
    try:
        ExtractedReceipt.model_validate({"is_receipt": "maybe"})
    except ValidationError as error:
        return error
    raise AssertionError("expected a validation error")


@pytest.mark.parametrize(
    "error",
    [
        anthropic.APIConnectionError(request=httpx2.Request("POST", "https://example.test")),
        invalid_output(),
    ],
)
def test_api_and_output_errors_raise(error: Exception) -> None:
    extractor, _ = extractor_returning(error)
    with pytest.raises(ExtractionError):
        extractor.extract(b"x", "image/png")
