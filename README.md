# Fair Split

Split a restaurant receipt fairly from a photo. AI reads the receipt, a person reviews it, friends claim items from a shared link, and totals always add up to the cent.

Work in progress. The design is in [ARCHITECTURE.md](ARCHITECTURE.md), and decisions are recorded in [docs/decisions](docs/decisions/).

## Run locally

Requirements: Docker, Python 3.13 with [uv](https://docs.astral.sh/uv/), Node 26.

```powershell
Copy-Item .env.example .env   # then edit the values
docker compose up -d db
```

Backend and frontend instructions will be added as those parts are built.
