from fastapi import FastAPI

from app.api import health

app = FastAPI(title="Fair Split API")

# /health stays outside /api/v1 so it never changes with API versions (ARCHITECTURE.md section 10).
app.include_router(health.router)
