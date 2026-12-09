from typing import Annotated, Any

from fastapi import APIRouter, Header, Response, status

from app.api.deps import SessionDep, TokenDep
from app.core.etag import etag_matches, not_modified, set_cache_headers, version_etag
from app.schemas.bill import BillCreate, BillCreated, BillOut, BillUpdate
from app.schemas.split import SplitOut
from app.services import bills as bill_service
from app.services import organizer as organizer_service
from app.services import split as split_service

router = APIRouter(prefix="/bills", tags=["bills"])

IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)]
IfNoneMatch = Annotated[str | None, Header(alias="If-None-Match", max_length=1024)]

NOT_MODIFIED: dict[int | str, dict[str, Any]] = {
    status.HTTP_304_NOT_MODIFIED: {"description": "Unchanged since the given ETag"}
}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_bill(
    data: BillCreate, idempotency_key: IdempotencyKey, session: SessionDep, response: Response
) -> BillCreated:
    created = bill_service.create_bill(session, data, idempotency_key)
    response.headers["Location"] = f"/api/v1/bills/{created.share_token}"
    return created


# Clients poll the two GETs below every few seconds (ADR 0005). When nothing changed, the
# answer is 304 with no body.


@router.get("/{share_token}", response_model=BillOut, responses=NOT_MODIFIED)
def get_bill(
    share_token: str, session: SessionDep, response: Response, if_none_match: IfNoneMatch = None
) -> BillOut | Response:
    bill = bill_service.get_bill(session, share_token)
    etag = version_etag(bill.version)
    if etag_matches(if_none_match, etag):
        return not_modified(etag)
    set_cache_headers(response, etag)
    return bill


@router.get("/{share_token}/split", response_model=SplitOut, responses=NOT_MODIFIED)
def get_split(
    share_token: str, session: SessionDep, response: Response, if_none_match: IfNoneMatch = None
) -> SplitOut | Response:
    split = split_service.get_split(session, share_token)
    etag = version_etag(split.version)
    if etag_matches(if_none_match, etag):
        return not_modified(etag)
    set_cache_headers(response, etag)
    return split


@router.patch("/{share_token}")
def update_bill(
    share_token: str, data: BillUpdate, token: TokenDep, session: SessionDep, response: Response
) -> BillOut:
    bill = organizer_service.update_bill(session, share_token, token, data)
    set_cache_headers(response, version_etag(bill.version))
    return bill


@router.delete("/{share_token}", status_code=status.HTTP_204_NO_CONTENT)
def delete_bill(share_token: str, token: TokenDep, session: SessionDep) -> None:
    organizer_service.delete_bill(session, share_token, token)
