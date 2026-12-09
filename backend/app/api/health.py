from fastapi import APIRouter

from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> HealthResponse:
    # The database check (503 when it is down) is added in build step 3.
    return HealthResponse(status="ok")
