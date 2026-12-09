"""A stand-in for Claude in tests, CI and end-to-end runs. It never makes a network call."""

from app.ai.receipt import ExtractedItem, ExtractedReceipt, Extraction, ExtractionError

# Images containing these bytes make the fake behave differently, so tests can reach
# every outcome without a real photo.
NOT_A_RECEIPT_MARKER = b"fake:not-a-receipt"
FAILURE_MARKER = b"fake:fail"

SAMPLE_RECEIPT = ExtractedReceipt(
    is_receipt=True,
    currency="USD",
    items=[
        ExtractedItem(name="Margherita pizza", price_cents=1800),
        ExtractedItem(name="Caesar salad", price_cents=1200),
        ExtractedItem(name="Sparkling water", price_cents=500),
    ],
    subtotal_cents=3500,
    tax_cents=315,
    tip_cents=None,
    total_cents=3815,
)


class FakeReceiptExtractor:
    def __init__(self) -> None:
        self.calls = 0

    def extract(self, image: bytes, media_type: str) -> Extraction:
        self.calls += 1
        if FAILURE_MARKER in image:
            raise ExtractionError("The fake extractor was asked to fail.")
        receipt = (
            ExtractedReceipt(
                is_receipt=False,
                currency=None,
                items=[],
                subtotal_cents=None,
                tax_cents=None,
                tip_cents=None,
                total_cents=None,
            )
            if NOT_A_RECEIPT_MARKER in image
            else SAMPLE_RECEIPT
        )
        return Extraction(receipt=receipt, model="fake", input_tokens=0, output_tokens=0)
