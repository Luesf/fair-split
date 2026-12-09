from uuid import UUID

from fastapi import APIRouter, status

from app.api.deps import SessionDep, TokenDep
from app.schemas.participant import (
    ParticipantCreate,
    ParticipantOut,
    ParticipantSelected,
    ParticipantUpdate,
)
from app.services import participants as participant_service

router = APIRouter(prefix="/bills/{share_token}/participants", tags=["participants"])


@router.post("", status_code=status.HTTP_201_CREATED)
def add_participant(
    share_token: str, data: ParticipantCreate, token: TokenDep, session: SessionDep
) -> ParticipantOut:
    return participant_service.add_participant(session, share_token, token, data)


@router.patch("/{participant_id}")
def update_participant(
    share_token: str,
    participant_id: UUID,
    data: ParticipantUpdate,
    token: TokenDep,
    session: SessionDep,
) -> ParticipantOut:
    return participant_service.update_participant(session, share_token, token, participant_id, data)


@router.delete("/{participant_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_participant(
    share_token: str, participant_id: UUID, token: TokenDep, session: SessionDep
) -> None:
    participant_service.remove_participant(session, share_token, token, participant_id)


@router.post("/{participant_id}/select")
def select_participant(
    share_token: str, participant_id: UUID, session: SessionDep
) -> ParticipantSelected:
    return participant_service.select_participant(session, share_token, participant_id)
