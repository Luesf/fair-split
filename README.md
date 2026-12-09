# Fair Split

Split a restaurant receipt fairly from a photo. AI reads the receipt, a person reviews it, friends claim items from a shared link, and totals always add up to the cent.

Work in progress. The design is in [ARCHITECTURE.md](ARCHITECTURE.md), and decisions are recorded in [docs/decisions](docs/decisions/).

## Run locally

Requirements: Docker, Python 3.13 with [uv](https://docs.astral.sh/uv/), Node 26, and [pre-commit](https://pre-commit.com/) (`uv tool install pre-commit`).

```powershell
# Once
Copy-Item .env.example .env   # then change the values
pre-commit install

# Database (PostgreSQL 18 on localhost:5433)
docker compose up -d db

# Backend: http://127.0.0.1:8000/health and /docs
cd backend
uv sync
uv run alembic upgrade head
uv run fastapi dev app/main.py

# Frontend: http://localhost:5173 (in a second terminal; it forwards /api to the backend)
cd frontend
npm ci
npm run dev
```

## Reading receipts with Claude

By default `AI_EXTRACTOR=fake`: scanning returns a sample receipt and never calls the Claude API, so the app, tests and CI cost nothing. To read real photos, put `AI_EXTRACTOR=claude` and your Claude Console API key in `.env` (`ANTHROPIC_API_KEY=...`) and restart the backend. Photos are read in memory and never stored. To try one photo without the app:

```powershell
cd backend; uv run python -m scripts.extract_receipt C:\path\to\receipt.jpg
```

## Checks

```powershell
pre-commit run --all-files                     # lint, format and type checks, secret scan
cd backend; uv run pytest                       # backend tests (needs the database running)
cd frontend; npm test                           # frontend tests
```

CI runs the same checks plus a full-history secret scan on every push.
