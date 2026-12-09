"""Conditional GET with ETags (RFC 9110 section 13), used for polling (ADR 0005)."""

from fastapi import Response, status

# no-cache: the browser may keep the response but must check with the server before using
# it, which it does by sending If-None-Match. private: shared caches must not store it.
CACHE_CONTROL = "private, no-cache"


def version_etag(version: int) -> str:
    # Strong ETag: the bill's version changes on every change to it.
    return f'"{version}"'


def etag_matches(if_none_match: str | None, etag: str) -> bool:
    """True if the client's If-None-Match header names this ETag (or is "*").

    If-None-Match uses weak comparison, so W/"3" matches "3".
    """
    if if_none_match is None:
        return False
    candidates = (tag.strip().removeprefix("W/") for tag in if_none_match.split(","))
    return any(tag in ("*", etag) for tag in candidates)


def not_modified(etag: str) -> Response:
    return Response(
        status_code=status.HTTP_304_NOT_MODIFIED,
        headers={"ETag": etag, "Cache-Control": CACHE_CONTROL},
    )


def set_cache_headers(response: Response, etag: str) -> None:
    response.headers["ETag"] = etag
    response.headers["Cache-Control"] = CACHE_CONTROL
