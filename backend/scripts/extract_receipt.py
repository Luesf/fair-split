"""Read one receipt photo with the real Claude API and print the result.

This is the only code that calls Claude outside the running app; tests and CI never do.
It costs a fraction of a cent per photo. The photo is read and not stored anywhere.

    cd backend; uv run python -m scripts.extract_receipt C:\\path\\to\\receipt.jpg

Needs ANTHROPIC_API_KEY in the repository's .env (or an `ant auth login` profile).
"""

import sys
import time
from pathlib import Path

import anthropic

from app.ai.claude import ClaudeReceiptExtractor
from app.ai.receipt import ExtractionError
from app.config import get_settings
from app.services.extraction import ALLOWED_TYPES

SUFFIX_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = Path(sys.argv[1])
    media_type = SUFFIX_TYPES.get(path.suffix.lower())
    if media_type not in ALLOWED_TYPES:
        print("Use a .jpg, .png or .webp file.")
        return 2

    settings = get_settings()
    key = settings.anthropic_api_key.get_secret_value() if settings.anthropic_api_key else ""
    client = anthropic.Anthropic(api_key=key or None, timeout=30.0, max_retries=2)
    extractor = ClaudeReceiptExtractor(client, settings.extraction_model)

    started = time.perf_counter()
    try:
        extraction = extractor.extract(path.read_bytes(), media_type)
    except ExtractionError as error:
        print(f"Failed: {error} ({error.__cause__!r})")
        return 1
    seconds = time.perf_counter() - started

    print(extraction.receipt.model_dump_json(indent=2))
    print(
        f"model={extraction.model} input_tokens={extraction.input_tokens} "
        f"output_tokens={extraction.output_tokens} seconds={seconds:.1f}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
