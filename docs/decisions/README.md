# Architecture Decision Records

One short record per significant decision: context, options, choice, consequences. A decision that changes is not edited away; a new record supersedes it.

| # | Decision | Status |
| --- | --- | --- |
| [0001](0001-postgresql-sqlalchemy-alembic.md) | PostgreSQL from day one, with SQLAlchemy 2.0 and Alembic | Accepted |
| [0002](0002-money-as-integer-cents.md) | Money as integer cents, split with the largest remainder method | Accepted |
| [0003](0003-one-reviewed-claude-call-per-receipt.md) | One structured Claude Haiku 5.5 call per receipt, always reviewed | Accepted |
| [0004](0004-no-accounts-hashed-bearer-tokens.md) | No accounts: three hashed bearer tokens and an organizer-made list of people | Accepted |
| [0005](0005-polling-with-etag.md) | Polling with ETag instead of WebSockets | Accepted |
| [0006](0006-never-store-receipt-images.md) | Receipt images are never stored | Accepted |
| [0007](0007-typescript-6-with-eslint.md) | TypeScript 6.0 with ESLint, not TypeScript 7 with oxlint | Accepted |
| [0008](0008-idempotency-responses-expire.md) | Stored idempotent responses expire after 24 hours | Accepted |
| [0009](0009-image-upload-and-rate-limits.md) | Receipt photos as a raw request body, with in-memory rate limits | Accepted |

To add one, copy the shape of an existing record and use the next number.
