from typing import Annotated

from fastapi import APIRouter, Depends, Request
from starlette.concurrency import run_in_threadpool

from app.api.deps import SessionDep
from app.schemas.extraction import ExtractionOut
from app.services import extraction as extraction_service

router = APIRouter(prefix="/extractions", tags=["extractions"])

ExtractorDep = Annotated[
    extraction_service.ReceiptExtractor, Depends(extraction_service.get_extractor)
]
LimitsDep = Annotated[extraction_service.ExtractionLimits, Depends(extraction_service.get_limits)]

# The image is the raw request body with its Content-Type, so no multipart parser is
# needed (ADR 0009).
IMAGE_BODY = {
    "requestBody": {
        "required": True,
        "content": {
            media_type: {"schema": {"type": "string", "format": "binary"}}
            for media_type in extraction_service.ALLOWED_TYPES
        },
    }
}


@router.post("", openapi_extra=IMAGE_BODY)
async def extract_receipt(
    request: Request, session: SessionDep, extractor: ExtractorDep, limits: LimitsDep
) -> ExtractionOut:
    image = await _read_limited(request, extraction_service.MAX_IMAGE_BYTES + 1)
    # Behind a proxy this is the proxy's address; step 10 configures forwarded headers.
    client_key = request.client.host if request.client else "unknown"
    # The service blocks (database, and a Claude call of up to 30 s), so it runs in the
    # thread pool instead of stalling every other request on the event loop.
    return await run_in_threadpool(
        extraction_service.extract_receipt,
        session,
        extractor,
        limits,
        image,
        request.headers.get("content-type"),
        client_key,
    )


async def _read_limited(request: Request, max_bytes: int) -> bytes:
    """Read the body, but stop once it is too large instead of holding all of it."""
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) >= max_bytes:
            break
    return bytes(body)
