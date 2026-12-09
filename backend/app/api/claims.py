from uuid import UUID

from fastapi import APIRouter, status

from app.api.deps import SessionDep, TokenDep
from app.services import claims as claim_service

# Addressed by item and person, so one endpoint serves both "I had this" and the organizer
# assigning it to someone (ARCHITECTURE.md section 10). PUT and DELETE are idempotent.
router = APIRouter(
    prefix="/bills/{share_token}/items/{item_id}/claims/{participant_id}", tags=["claims"]
)


@router.put("", status_code=status.HTTP_204_NO_CONTENT)
def claim_item(
    share_token: str, item_id: UUID, participant_id: UUID, token: TokenDep, session: SessionDep
) -> None:
    claim_service.claim_item(session, share_token, token, item_id, participant_id)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def unclaim_item(
    share_token: str, item_id: UUID, participant_id: UUID, token: TokenDep, session: SessionDep
) -> None:
    claim_service.unclaim_item(session, share_token, token, item_id, participant_id)
