# CLAUDE.md: Fair Split

Split a restaurant receipt fairly from a photo: AI reads the receipt, a person reviews it, friends claim items from a shared link, and totals always add up to the cent.

**Read ARCHITECTURE.md before any work.** It is the design you must follow. If a task needs something it does not allow, stop and propose a change to it.

## Stack

- Backend: Python 3.13, FastAPI, Pydantic, SQLAlchemy 2.0, Alembic, uv
- Frontend: Node LTS, React, TypeScript (strict), Vite, React Router, TanStack Query
- Database: PostgreSQL (Docker Compose locally)
- AI: Anthropic Python SDK, used only in `backend/app/ai/`
- Quality: Ruff, mypy, pytest, Hypothesis, ESLint, Prettier, Vitest, Playwright, pre-commit, GitHub Actions

Pin exact versions at setup and update this list if anything changes. Development is on Windows, so give PowerShell commands.

## Commands

| Task | Command |
| --- | --- |
| Start database | `docker compose up -d db` |
| Install backend | `cd backend; uv sync` |
| Run migrations | `cd backend; uv run alembic upgrade head` |
| Run backend | `cd backend; uv run fastapi dev app/main.py` |
| Backend tests | `cd backend; uv run pytest` |
| Backend lint and types | `cd backend; uv run ruff check .; uv run ruff format --check .; uv run mypy app` |
| Install frontend | `cd frontend; npm ci` |
| Run frontend | `cd frontend; npm run dev` |
| Frontend tests | `cd frontend; npm test` |
| Frontend lint and types | `cd frontend; npm run lint; npm run typecheck` |
| End-to-end tests | `cd frontend; npm run e2e` (backend running with `AI_EXTRACTOR=fake`) |
| All checks | `pre-commit run --all-files` |

Correct this table once the repository is set up.

## How to work with Luis

This project is for learning and for a portfolio. Luis must be able to explain every line.

1. **Plan before code.** Start every feature in plan mode: approach, files to touch, trade-offs. Wait for approval.
2. **Small steps.** One feature or layer at a time, in the build order in ARCHITECTURE.md section 17. Each step ends with something that runs, passing tests and a commit.
3. **Explain the why** in a sentence Luis could repeat in an interview. The first time a standard applies, name it and explain it.
4. **Luis writes the core logic:** `backend/app/domain/` (largest remainder, splitting, settlement) and the review-screen reconciliation rules. Review and give hints first; a full answer only when asked.
5. **Keep it simple.** No new libraries, layers or patterns the code does not need yet. Flag over-engineering, including your own.
6. **Tests come with the feature,** in the same commit.
7. **Be honest about uncertainty.** Say when something is a guess; check docs for library and API details.
8. **Writing style:** clear and concise, no em dashes.

## Standards and how to apply them

Name the standard when you justify a choice. If you cannot justify a choice against one, rework it.

- **Cosmic Python:** routes call services, services call repositories and the domain, never the reverse. `domain/` is pure Python with no I/O.
- **FastAPI Best Practices and the Full Stack FastAPI Template:** folders as in ARCHITECTURE.md section 5; schemas separate from models; dependencies through `Depends`.
- **Bulletproof React:** `app/`, `features/`, `components/`, `lib/`; features do not import from each other; no `fetch` in components.
- **PEP 8, type hints, TypeScript strict:** enforced by Ruff, mypy (strict), ESLint and Prettier. All must pass.
- **Twelve-Factor App:** config and secrets from environment variables only; logs to stdout.
- **Zalando REST guidelines and RFC 9457:** methods and status codes as in ARCHITECTURE.md section 10; every error is a Problem Details body with `request_id`.
- **OWASP Top 10 and API Security Top 10:** validate all input, check the token on every write, return only needed fields, rate limit extraction.
- **Conventional Commits:** `feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`. One feature per branch; CI green before merging to main.
- **ADRs:** a new significant decision gets a short record in `docs/decisions/` (context, options, choice, consequences).

## Review checklist (Google Code Review guide)

Before presenting any change, check and report:

- [ ] Design: right layer, follows ARCHITECTURE.md, no layer rule broken
- [ ] Functionality: does what the step asked; edge cases handled (zero, empty, one person, rounding)
- [ ] Simplicity: nothing added that the step does not need
- [ ] Tests: new behavior covered, including error status codes
- [ ] Naming and comments: clear names; comments explain why, not what
- [ ] Security: OWASP items above; no secrets, tokens or personal data in code or logs
- [ ] Tools: Ruff, mypy, ESLint, Prettier and tests all pass

## Never

- Never commit secrets, `.env` files or real receipt photos.
- Never store receipt images anywhere (disk, database, logs, cache).
- Never use floats for money.
- Never call the Claude API in tests or CI; use the fake extractor.
- Never change the database schema without an Alembic migration.
- Never skip, delete or weaken a test to make CI pass.
- Never write code in `domain/` unless Luis asks you to.
- Never add a dependency without saying why and getting approval.
- Never push to `main` directly.
