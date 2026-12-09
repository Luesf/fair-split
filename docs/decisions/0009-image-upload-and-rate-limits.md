# 0009: Receipt photos as a raw request body, with in-memory rate limits

Status: Accepted (2026-12-09)

## Context

`POST /extractions` takes one receipt photo and calls Claude, which costs money per call. ARCHITECTURE.md section 13 asks for a 10 MB limit, a per-IP rate limit and a daily cap. FastAPI reads file uploads (`UploadFile`) only with the extra `python-multipart` library, and may spool large uploads to a temporary file on disk, which conflicts with ADR 0006 (images never touch disk).

## Options

1. Multipart upload with `UploadFile`: a new dependency, and possible temporary files.
2. The photo as the raw request body with its `Content-Type` (for example `image/jpeg`), read in memory up to 10 MB.
3. For limits: Redis or a Postgres table, or a counter in the server's memory.

## Decision

Option 2 for the upload: no new dependency, the image stays in memory, and the server stops reading once the body passes 10 MB. The server checks the file's first bytes, not only its header, and accepts JPEG, PNG and WebP, the formats Claude reads. The browser turns every other photo, including iPhone HEIC, into a JPEG of at most 1500 px before upload.

For limits, a small fixed-window counter in memory (`core/rate_limit.py`): 10 photos per client per hour, and 200 real Claude calls per day across everyone. Cached results do not count toward the daily cap. Both numbers are environment settings.

## Consequences

- No new dependency, and no temporary files.
- The OpenAPI document lists the three image types instead of a form field.
- Counters reset when the server restarts, and each server process counts on its own. That is acceptable for a single small instance; with several instances the limits would move to a shared store.
- Behind a proxy, every client looks like the proxy's address until step 10 configures forwarded headers.
