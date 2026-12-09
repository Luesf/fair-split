from typing import Annotated

from fastapi import APIRouter, Header, Response, status

from app.api.deps import SessionDep
from app.schemas.bill import BillCreate, BillCreated, BillOut
from app.services import bills as bill_service

router = APIRouter(prefix="/bills", tags=["bills"])

IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_bill(
    data: BillCreate, idempotency_key: IdempotencyKey, session: SessionDep, response: Response
) -> BillCreated:
    created = bill_service.create_bill(session, data, idempotency_key)
    response.headers["Location"] = f"/api/v1/bills/{created.share_token}"
    return created


@router.get("/{share_token}")
def get_bill(share_token: str, session: SessionDep) -> BillOut:
    return bill_service.get_bill(session, share_token)
