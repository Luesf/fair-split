# 0003: One structured Claude Haiku 5.5 call per receipt, always reviewed

Status: Accepted (2026-12-08)

## Context

Typing a receipt in by hand is the slowest part of splitting a bill. A vision model can read the receipt, but it can make mistakes and every call costs money.

## Options

1. Traditional OCR plus hand-written parsing rules.
2. Several model calls per receipt (for example, read, then check).
3. One Claude call per receipt with structured output, followed by human review.

## Decision

Option 3. One call to Claude Haiku 5.5 at low effort, with the image and a short fixed instruction, returning items, subtotal, tax, tip, total and currency in a Pydantic schema. Nothing the model returns is saved until the organizer reviews it and the numbers reconcile. A larger model is used only if a manual check on about 10 sample receipts shows too many misses.

## Consequences

- Cost per receipt is low and visible in the logs (tokens per call).
- Model output is treated as untrusted input: it is validated against the schema and the money rules, and a person checks it.
- Results are cached by image hash, so retries don't pay twice.
- The app still works without AI: if extraction fails, the organizer types the receipt in.
- Tests and CI use a fake extractor and never call the real API.
