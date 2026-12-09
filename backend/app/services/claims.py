"""Claiming items, by a person for themselves or by the organizer for anyone."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.domain.bill import BillStatus
from app.models import Bill, Item
from app.repositories import claims as claims_repo
from app.services.auth import require_admin_or_participant
from app.services.bills import load_bill, mark_changed
from app.services.errors import BillLocked, ItemNotFound, ParticipantNotFound


def claim_item(
    session: Session, share_token: str, token: str | None, item_id: UUID, participant_id: UUID
) -> None:
    bill, item = _load_for_claim(session, share_token, token, item_id, participant_id)
    if claims_repo.add(session, item, participant_id):
        mark_changed(bill)
    session.commit()


def unclaim_item(
    session: Session, share_token: str, token: str | None, item_id: UUID, participant_id: UUID
) -> None:
    bill, item = _load_for_claim(session, share_token, token, item_id, participant_id)
    if claims_repo.remove(session, item, participant_id):
        mark_changed(bill)
    session.commit()


def _load_for_claim(
    session: Session, share_token: str, token: str | None, item_id: UUID, participant_id: UUID
) -> tuple[Bill, Item]:
    bill = load_bill(session, share_token, for_update=True)
    require_admin_or_participant(bill, token, participant_id)
    if not any(p.id == participant_id for p in bill.participants):
        raise ParticipantNotFound("This person is not on the bill.")
    item = next((i for i in bill.items if i.id == item_id), None)
    if item is None:
        raise ItemNotFound("This item is not on the bill.")
    if bill.status == BillStatus.LOCKED:
        raise BillLocked("The organizer locked this bill, so claims can no longer change.")
    return bill, item
