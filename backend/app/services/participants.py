"""The organizer's list of people, and friends picking their name (ARCHITECTURE.md section 9)."""

from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.tokens import hash_token, new_token
from app.models import Bill, Participant
from app.repositories import participants as participants_repo
from app.schemas.participant import (
    ParticipantCreate,
    ParticipantOut,
    ParticipantSelected,
    ParticipantUpdate,
)
from app.services.auth import require_admin
from app.services.bills import load_bill, mark_changed
from app.services.errors import (
    NameAlreadyPicked,
    NameTaken,
    ParticipantNotFound,
    TooManyParticipants,
)

# ARCHITECTURE.md section 14.
MAX_PARTICIPANTS = 50


def add_participant(
    session: Session, share_token: str, token: str | None, data: ParticipantCreate
) -> ParticipantOut:
    bill = load_bill(session, share_token, for_update=True)
    require_admin(bill, token)
    if len(bill.participants) >= MAX_PARTICIPANTS:
        raise TooManyParticipants(f"A bill can have at most {MAX_PARTICIPANTS} people.")
    _check_name_is_free(bill, data.display_name)

    next_position = max((p.position for p in bill.participants), default=-1) + 1
    participant = Participant(display_name=data.display_name, position=next_position, paid_cents=0)
    participants_repo.add(session, bill, participant)
    mark_changed(bill)
    _commit(session)
    return ParticipantOut.model_validate(participant)


def update_participant(
    session: Session,
    share_token: str,
    token: str | None,
    participant_id: UUID,
    data: ParticipantUpdate,
) -> ParticipantOut:
    bill = load_bill(session, share_token, for_update=True)
    require_admin(bill, token)
    participant = _find(bill, participant_id)

    if data.display_name is not None and data.display_name != participant.display_name:
        _check_name_is_free(bill, data.display_name, ignore=participant)
        participant.display_name = data.display_name
    if data.release:
        # The old token stops working; the name can be picked again.
        participant.token_hash = None
    mark_changed(bill)
    _commit(session)
    return ParticipantOut.model_validate(participant)


def remove_participant(
    session: Session, share_token: str, token: str | None, participant_id: UUID
) -> None:
    bill = load_bill(session, share_token, for_update=True)
    require_admin(bill, token)
    participant = _find(bill, participant_id)
    if participant.paid_cents > 0:
        # Without this person's payment the rest no longer covers the total, so clear all
        # payments and let the organizer record them again (ARCHITECTURE.md section 8).
        for other in bill.participants:
            other.paid_cents = 0
    participants_repo.delete(session, bill, participant)
    mark_changed(bill)
    session.commit()


def select_participant(
    session: Session, share_token: str, participant_id: UUID
) -> ParticipantSelected:
    """ "This is me": pick a free name and get the token for it. Needs no token."""
    bill = load_bill(session, share_token, for_update=True)
    participant = _find(bill, participant_id)
    if participant.token_hash is not None:
        raise NameAlreadyPicked(
            "Someone already picked this name. Ask the organizer to release it if it is yours."
        )

    participant_token = new_token()
    participant.token_hash = hash_token(participant_token)
    mark_changed(bill)
    session.commit()
    return ParticipantSelected(
        participant_token=participant_token, participant=ParticipantOut.model_validate(participant)
    )


def _find(bill: Bill, participant_id: UUID) -> Participant:
    for participant in bill.participants:
        if participant.id == participant_id:
            return participant
    raise ParticipantNotFound("This person is not on the bill.")


def _check_name_is_free(bill: Bill, name: str, ignore: Participant | None = None) -> None:
    # casefold, not lower: also matches names like "Straße" and "STRASSE".
    wanted = name.casefold()
    if any(p is not ignore and p.display_name.casefold() == wanted for p in bill.participants):
        raise NameTaken(f'"{name}" is already on the list.')


def _commit(session: Session) -> None:
    try:
        session.commit()
    except IntegrityError as error:
        # The database's case-insensitive unique index is the final guard on names.
        session.rollback()
        raise NameTaken("That name is already on the list.") from error
