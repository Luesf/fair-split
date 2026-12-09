"""Who is calling, and what they may do (ARCHITECTURE.md section 9).

401 (NotAuthenticated): no token, or one that matches nobody on this bill.
403 (NotAllowed): a valid token without permission for this action.
"""

from uuid import UUID

from app.core.tokens import token_matches
from app.models import Bill
from app.services.errors import NotAllowed, NotAuthenticated


def _participant_for_token(bill: Bill, token: str) -> UUID | None:
    for participant in bill.participants:
        if participant.token_hash is not None and token_matches(token, participant.token_hash):
            return participant.id
    return None


def require_admin(bill: Bill, token: str | None) -> None:
    if token is None:
        raise NotAuthenticated("This action needs the organizer's token.")
    if token_matches(token, bill.admin_token_hash):
        return
    if _participant_for_token(bill, token) is not None:
        raise NotAllowed("Only the organizer can do this.")
    raise NotAuthenticated("The token is not valid for this bill.")


def require_admin_or_participant(bill: Bill, token: str | None, participant_id: UUID) -> None:
    """Allow the organizer, or the participant acting for themselves."""
    if token is None:
        raise NotAuthenticated("Pick your name first, or use the organizer's token.")
    if token_matches(token, bill.admin_token_hash):
        return
    caller = _participant_for_token(bill, token)
    if caller is None:
        raise NotAuthenticated("The token is not valid for this bill.")
    if caller != participant_id:
        raise NotAllowed("You can only claim items for yourself.")
