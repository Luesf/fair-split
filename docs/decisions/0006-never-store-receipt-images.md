# 0006: Receipt images are never stored

Status: Accepted (2026-12-08)

## Context

Receipt photos can show card digits, names, locations and times. Once the items are extracted and reviewed, the app has no use for the image.

## Options

1. Store images (for example, in object storage) for re-processing or display.
2. Process images in memory and discard them.

## Decision

Option 2. The image is read in memory, hashed (SHA-256, for the extraction cache), sent to Claude and discarded. It is never written to disk, the database, logs or any cache. The browser resizes it before upload.

## Consequences

- Less personal data held, and nothing to leak or delete later.
- A receipt can't be re-extracted without uploading it again. The cache keyed by hash covers retries.
- No real receipt photos are committed to the repository; tests use fake extractor fixtures.
