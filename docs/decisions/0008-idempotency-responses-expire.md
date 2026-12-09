# 0008: Stored idempotent responses expire after 24 hours

Status: Accepted (2026-12-08)

## Context

`POST /bills` takes an `Idempotency-Key`, so a retry after a lost response returns the first response instead of creating a second bill. That first response holds the admin token, which is otherwise stored only as a hash (ADR 0004). To replay it, the server must keep it somewhere.

## Options

1. Store the full response, including the admin token, with no expiry.
2. Store the full response and ignore and delete it after 24 hours.
3. Don't include the admin token on a replay. The client could then lose admin access in exactly the case idempotency exists for.
4. Encrypt the stored response. This needs key management the project does not otherwise have.

## Decision

Option 2. Each idempotency record also stores a SHA-256 hash of the request body, so a key reused with a different body gets 409. Records older than 24 hours are ignored and replaced; the scheduled cleanup in step 9 deletes them.

## Consequences

- Retries within a day are safe and return the same tokens.
- For up to 24 hours after a bill is created, a database leak could expose its admin token. After that, only the hash remains.
- The `idempotency_keys` table gains a `request_hash` column, which the original data model in ARCHITECTURE.md did not list.
