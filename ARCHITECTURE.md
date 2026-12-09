# Fair Split: Architecture

Status: draft (Dec 9, 2026). Written by Luis with Claude's help. Claude Code must follow this document and propose changes to it instead of quietly breaking it.

## 1. What it is

One person uploads a receipt photo, checks what the AI read, and shares a link. Everyone opens the link on their own phone, taps what they ate, and the app splits the bill (tax and tip included) and shows who owes whom with the fewest transfers.

## 2. Goals and non-goals

**Goals (v1)**

1. Receipt photo to an editable item list with one small Claude API call.
2. A review screen: nothing the AI reads is saved until a person confirms it.
3. Shareable link, no accounts. The organizer creates the list of people; each person picks their name and claims items on their own phone.
4. Any item can be split evenly between the people who claimed it.
5. The organizer can assign items to anyone, for example a friend without a phone.
6. Tax and tip split in proportion to each person's subtotal.
7. Per-person totals always add up to the receipt total, to the cent.
8. Settle-up view with few transfers (at most one fewer than the number of people).
9. Receipt images are never stored.
10. Works well on a phone; deployed to a live URL.

**Non-goals (v1):** payments, user accounts, currency conversion, uneven shares of one item, such as one person paying for 2 of 3 tacos (any item can still be split evenly between any number of people), several receipts per bill, WebSockets, offline support.

## 3. Standards applied

These are the portfolio standards. Each one comes with the concrete rule it implies in this project.

| Standard | Rule in Fair Split |
| --- | --- |
| Cosmic Python (Architecture Patterns with Python) | Routes call services, services call repositories and the domain, never the reverse. Business rules live in `domain/` as plain Python with no I/O. |
| Full Stack FastAPI Template, FastAPI Best Practices (zhanymkanov) | Backend folders as in section 5. Pydantic schemas separate from database models. Dependencies (DB session, settings, AI client) injected with `Depends` so tests can replace them. |
| Bulletproof React | Frontend split into `app/`, `features/`, `components/`, `lib/`. Each feature owns its components, hooks and API calls. Features do not import from each other. |
| PEP 8 and type hints | Every function typed. Ruff and mypy (strict) must pass. |
| TypeScript strict mode | `strict: true`, no `any`. ESLint and Prettier must pass. |
| The Twelve-Factor App | All config and secrets from environment variables. Logs written to stdout as a stream. The same Docker image runs locally and in production. |
| OWASP Top 10 and API Security Top 10 | Validate every input with Pydantic. Check authorization on every write (section 9). Return only the fields a caller needs. Rate limit the extraction endpoint. |
| Zalando RESTful API Guidelines | Plural resource nouns, `snake_case` JSON, correct methods and status codes, `/api/v1` prefix. |
| RFC 9457 Problem Details | Every error response uses one JSON shape (section 11). |
| Architecture Decision Records | One short record per decision in `docs/decisions/`. The first ones are listed in section 15. |
| Conventional Commits | `feat: add receipt upload`, `fix: tip rounding`, `test: ...`, `docs: ...`. |
| Google Code Review guide | Every change Claude proposes is checked against the review checklist in CLAUDE.md. |
| Claude Code best practices | CLAUDE.md kept short; each feature starts in plan mode; small, verifiable steps. |

## 4. Main flow

```
Organizer
1. Pick photo; the browser resizes it
2. POST /extractions  ->  server calls Claude once, returns items and totals (nothing saved)
3. Review screen: fix items, tax and tip until the numbers add up
4. POST /bills        ->  saves the reviewed bill, returns the share link and an admin token
5. Add everyone's names ->  POST /participants (can add more later)
Friends
6. Open the link, tap "I'm Ana"  ->  POST /participants/{id}/select, get a participant token
7. Tap items                     ->  PUT or DELETE a claim
   (the organizer can also assign items to anyone, using the admin token)
8. The page polls GET /bills/{share_token} every few seconds (ETag, 304 when unchanged)
9. Organizer marks who paid      ->  PATCH /bills/{share_token}
10. Everyone sees GET /bills/{share_token}/split: per-person totals and transfers
```

The AI output lives only in the organizer's browser until they confirm it, so the database only ever holds reviewed data.

## 5. Folder structure

```
fair-split/
├── backend/
│   ├── app/
│   │   ├── main.py           App setup, middleware, routers
│   │   ├── config.py         Settings from environment variables
│   │   ├── api/              Routes: HTTP in and out only
│   │   ├── schemas/          Pydantic request and response models
│   │   ├── services/         Use cases: create bill, claim item, compute split, extract receipt
│   │   ├── domain/           Pure logic: money, splitting, settlement
│   │   ├── repositories/     Database queries
│   │   ├── models/           SQLAlchemy tables
│   │   ├── ai/               Claude receipt extractor and a fake for tests
│   │   └── core/             Logging, request IDs, errors, tokens, rate limiting
│   ├── migrations/           Alembic
│   ├── scripts/              Manual tools, such as reading one real receipt with Claude
│   ├── tests/                unit/ (domain, services), integration/ (API with Postgres), fixtures/
│   ├── pyproject.toml        Dependencies and Ruff, mypy, pytest settings (uv.lock pins versions)
│   └── Dockerfile            Added in step 10
├── frontend/
│   ├── src/
│   │   ├── app/              Routes and providers
│   │   ├── features/         review/ (scan and check a receipt), bill/, settle/
│   │   ├── components/       Shared UI pieces
│   │   ├── lib/              API client, money formatting, image resizing
│   │   └── testing/          Test setup and helpers
│   ├── e2e/                  Playwright
│   └── package.json          Scripts and dependencies (package-lock.json pins versions)
├── docs/decisions/           ADRs
├── docker-compose.yml        Local PostgreSQL
├── .env.example
├── .gitattributes            LF line endings on every platform
├── .pre-commit-config.yaml   Checks run before each commit
├── .github/workflows/ci.yml
├── ARCHITECTURE.md
├── CLAUDE.md
└── README.md
```

## 6. Layers and what each may call

| Layer | May call | Must not |
| --- | --- | --- |
| `api/` | `services/`, `schemas/` | Query the database, call Claude, contain business rules |
| `services/` | `domain/`, `repositories/`, `ai/` | Know about HTTP (no `Request`, no status codes) |
| `domain/` | Standard library only | Do I/O, read settings, log, use floats for money |
| `repositories/` | `models/`, SQLAlchemy | Contain business rules |
| `ai/` | Anthropic SDK | Be imported by anything except `services/` |

Frontend: components never call `fetch` directly; all requests go through `lib/` API functions, and server data is held in TanStack Query (which also does the polling).

## 7. Money rules

1. **Integer cents everywhere:** Python `int`, SQL `BIGINT`, JSON integers. No floats. The frontend formats for display only.
2. **One currency per bill,** stored as an ISO 4217 code for display.
3. **Item shares:** an item claimed by k people is split into k parts with the largest remainder method. Everyone gets the rounded-down share, and leftover cents go to the largest fractional parts, ties broken by the order the organizer added people. Parts always sum to the item price.
4. **Tax and tip** are each allocated in proportion to each person's item subtotal with the same method, so each sums exactly to its amount.
5. **Invariant:** per-person totals sum to the receipt total. The split service checks this and raises an error rather than return a wrong answer.
6. **Unclaimed items** are shown as an "unclaimed" amount. Settle-up appears only when everything is claimed.
7. **Reconciliation on review:** if items do not add up to the subtotal, or subtotal + tax + tip does not equal the total, the review screen shows the difference and blocks saving until fixed. The server checks the same rule.
8. **Tip:** from the receipt if printed; otherwise the organizer enters an amount or a percentage, converted to cents once when saving.

Property-based tests (Hypothesis) check rules 3 to 5 on thousands of random bills.

## 8. Settle-up

Each person's balance is what they paid minus what they owe. Greedy method: repeatedly match the largest debtor with the largest creditor and transfer the smaller amount. This needs at most n - 1 transfers. The true minimum is a hard problem in general, so v1 uses the greedy method and says so honestly. With one payer, which is the common case, the result is optimal: everyone pays the payer.

Recorded payments are either all zero or add up exactly to the bill total, so balances always sum to zero. Changing the total, or removing someone who paid, clears the payments and the organizer records them again.

## 9. Data model and access

```
bills         id UUID PK, share_token TEXT UNIQUE, admin_token_hash TEXT, title TEXT,
              currency CHAR(3), subtotal_cents, tax_cents, tip_cents, total_cents BIGINT,
              status TEXT ('open' | 'locked'), version INT, created_at, expires_at TIMESTAMPTZ
items         id UUID PK, bill_id FK, name TEXT, price_cents BIGINT >= 0, position INT
participants  id UUID PK, bill_id FK, display_name TEXT (unique per bill, case-insensitive),
              token_hash TEXT NULL (set when someone picks the name), position INT, paid_cents BIGINT DEFAULT 0, created_at TIMESTAMPTZ
claims        item_id FK, participant_id FK, PRIMARY KEY (item_id, participant_id)
idempotency_keys   key TEXT PK, request_hash TEXT, response_json JSONB, created_at TIMESTAMPTZ
                   (expires after 24 hours; ADR 0008)
extraction_cache   image_sha256 TEXT PK, result_json JSONB, created_at TIMESTAMPTZ
```

Child rows are deleted with their bill (`ON DELETE CASCADE`). The split is computed on each request and never stored, so it cannot go stale.

**No accounts, three tokens** (each 128 random bits, never logged). The participant and admin tokens are stored hashed and sent as `Authorization: Bearer`. The share token is part of the link and stored as is, because it only grants read access to data the database already holds:

| Token | Held by | Allows |
| --- | --- | --- |
| `share_token` | Anyone with the link | Read the bill, pick a name that is still free |
| `participant_token` | One person's browser (localStorage) | Claim and unclaim items for that person |
| `admin_token` | The organizer's browser | Edit the bill, manage the list of people, assign any item to anyone, set payers, lock or delete |

**Organizer-created list of people.** Friends do not type their own names; they pick from the list the organizer made. This avoids duplicates and typos ("Ana" and "ana"), lets the organizer handle someone without a phone, and keeps the UI to one tap. A name can be picked only once; picking it issues that person's token. If someone picks the wrong name or changes phones, the organizer releases the name (clears its token) so it can be picked again. Anyone with the link could pick a free name that is not theirs; that is an accepted trade-off for an app used among friends, and the organizer can fix it.

## 10. API endpoints

Base path `/api/v1`. Amounts in cents.

| Method and path | Auth | Purpose | Success | Errors |
| --- | --- | --- | --- | --- |
| `POST /extractions` | none | Upload image, get extracted receipt (not saved) | 200 | 400 unreadable, 413 too large, 415 wrong type, 422 not a receipt, 429 rate limit, 502 AI failed |
| `POST /bills` | `Idempotency-Key` header | Create a bill from reviewed data | 201 | 409 key reused with a different body, 422 numbers do not add up |
| `GET /bills/{share_token}` | none | Bill, items, participants, claims | 200 with `ETag`, or 304 | 404, 410 expired |
| `PATCH /bills/{share_token}` | admin | Edit items, charges, payers, status (body includes `version`) | 200 | 401, 403, 409 stale version, 422 |
| `DELETE /bills/{share_token}` | admin | Delete the bill | 204 | 401, 403, 404 |
| `POST /bills/{share_token}/participants` | admin | Add a person to the list | 201 | 401, 403, 409 name exists, 422 |
| `PATCH /bills/{share_token}/participants/{participant_id}` | admin | Rename, or release the name so it can be picked again | 200 | 401, 403, 404, 409 name exists |
| `DELETE /bills/{share_token}/participants/{participant_id}` | admin | Remove a person and their claims | 204 | 401, 403, 404 |
| `POST /bills/{share_token}/participants/{participant_id}/select` | none | "This is me": pick a free name, get a participant token | 200 | 404, 409 already picked |
| `PUT /bills/{share_token}/items/{item_id}/claims/{participant_id}` | that participant, or admin | Claim an item for that person | 204 | 401, 403, 404, 409 bill locked |
| `DELETE /bills/{share_token}/items/{item_id}/claims/{participant_id}` | that participant, or admin | Remove that claim | 204 | 401, 403, 404, 409 bill locked |
| `GET /bills/{share_token}/split` | none | Per-person totals, unclaimed amount, transfers | 200 | 404, 410 |
| `GET /health` | none | App and database check | 200 or 503 | |

- Claims are addressed by item and person, so one endpoint serves both a person claiming for themselves and the organizer assigning for someone else. The authorization rule: the token must belong to that participant, or be the admin token. A participant token for another person gets 403.
- Claims use `PUT` and `DELETE`, so a double tap or a retry gives the same result (idempotent by design).
- `POST /bills` is not naturally idempotent, so the browser sends an `Idempotency-Key`; a retry with the same key returns the first response.
- 401 means no valid token; 403 means a valid token without permission for this action.

## 11. Error handling

- Every error is an RFC 9457 Problem Details body: `type`, `title`, `status`, `detail`, `request_id`, plus field errors for 422.
- Services raise named errors (`BillLocked`, `NameTaken`, `VersionConflict`, `AmountsDoNotAddUp`). One handler in `core/errors.py` maps them to status codes.
- Unexpected errors return 500 with the request ID only; the traceback goes to the logs.
- Claude calls have a 30 s timeout and the SDK's built-in retries with exponential backoff (max 2). After that the API returns 502 and the UI offers manual entry.

## 12. Logging and request IDs

- Middleware reads `X-Request-ID` or creates one, adds it to every log line and to the response header. The UI shows it in error messages.
- Logs are JSON lines to stdout: time, level, request_id, method, path, status, duration_ms.
- Extraction calls also log model, input and output tokens, cache hit or miss, and duration, so cost per receipt is visible.
- Never logged: tokens, names, request bodies, images.

## 13. AI usage

Only receipt extraction uses the Claude API. Everything else is plain code.

- One call per receipt: the image plus a short fixed instruction, with structured output (a Pydantic schema) for items, subtotal, tax, tip, total and currency.
- Model: start with Claude Haiku 5.5 at low effort. Move up to a larger model only if a manual check on about 10 sample receipts shows too many misses.
- The browser resizes photos (long edge about 1500 px, JPEG) before upload to cut tokens.
- Results are cached by SHA-256 of the image, so retries never pay twice.
- Limits: 10 MB max, JPEG/PNG/WebP only (the browser converts HEIC and other photos to JPEG), per-IP rate limit and a daily cap (ADR 0009).
- The output is untrusted: it is validated against the schema and the money rules, and a person reviews it.
- Tests use a fake extractor. Only a manual script calls the real API.
- If extraction fails, the organizer can type the receipt in. The app works without AI.

## 14. Security and privacy

- Receipt images are read in memory, hashed, sent to Claude and discarded. Never written to disk, the database or logs.
- Bills expire after 30 days and are deleted by a scheduled cleanup; the organizer can delete one sooner.
- Only display names are stored. No emails, phones or IP addresses.
- Secrets only in environment variables; `.env` is git-ignored and `.env.example` lists the names.
- Input limits: max 200 items and 50 participants per bill; names up to 40 characters.
- CORS allows only the frontend origin. Bill pages are marked `noindex`.

## 15. First decisions (to record as ADRs at repository setup)

1. PostgreSQL from day one (in Docker locally) with SQLAlchemy 2.0 and Alembic.
2. Money as integer cents with the largest remainder method.
3. One structured Claude Haiku 5.5 call per receipt, always reviewed by a person.
4. No accounts: three hashed bearer tokens, and an organizer-created list of people instead of self sign-up.
5. Polling with ETag instead of WebSockets (WebSockets are saved for Virtual Queue).
6. Receipt images are never stored.

These are recorded as ADRs 0001 to 0006 in `docs/decisions/`. Later decisions (starting with 0007, TypeScript 6 with ESLint) are recorded there too.

## 16. Testing and deployment

- Unit: pytest and Hypothesis for `domain/`; services with fakes.
- Integration: every endpoint and status code against PostgreSQL in Docker.
- Frontend: Vitest and Testing Library for the review screen and money formatting.
- End to end: Playwright for upload, review, share, two people claiming, and settle-up, with the fake extractor.
- CI (GitHub Actions) runs lint, type checks and all tests on every push. No test calls the real Claude API.
- Deploy: frontend on Vercel; backend as a Docker image on Render or Railway with managed PostgreSQL. Check current free-tier limits before choosing. Migrations run before the app starts.

## 17. Build order

0. Repository setup: layout, tooling, pre-commit, CI, docker-compose, docs committed.
1. Money and splitting in `domain/`.
2. Settlement in `domain/`.
3. Database, `POST /bills`, `GET /bills/{share_token}`.
4. Participant list, name picking, claims (self and organizer), split endpoint.
5. Frontend with manual bill entry: create, add people, share, pick a name, claim, split view.
6. Polling with ETag.
7. Organizer edits, payers, lock and delete.
8. AI extraction and the review screen, including the reconciliation rules.
9. Hardening: expiry cleanup, logging, error UI.
10. Deploy, Playwright in CI, README and demo video.

## 18. Open questions

None right now.
