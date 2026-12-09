from fastapi import APIRouter, HTTPException, status

from app.api.deps import SessionDep
from app.schemas.health import HealthResponse
from app.services import health as health_service

router = APIRouter(tags=["health"])


@router.get("/health")
def health(session: SessionDep) -> HealthResponse:
    if not health_service.database_is_up(session):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The database is not reachable.")
    return HealthResponse(status="ok")
