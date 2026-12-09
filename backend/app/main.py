from fastapi import FastAPI

from app.api import bills, health
from app.core.errors import register_error_handlers
from app.core.request_id import RequestIdMiddleware

app = FastAPI(title="Fair Split API")

app.add_middleware(RequestIdMiddleware)
register_error_handlers(app)

# /health stays outside /api/v1 so it never changes with API versions (ARCHITECTURE.md section 10).
app.include_router(health.router)
app.include_router(bills.router, prefix="/api/v1")
