from uuid import UUID

from sqlalchemy.orm import Session

from app.models import Claim, Item


def add(session: Session, item: Item, participant_id: UUID) -> bool:
    """Claim an item. Returns False if it was already claimed (PUT is idempotent)."""
    if any(claim.participant_id == participant_id for claim in item.claims):
        return False
    item.claims.append(Claim(item_id=item.id, participant_id=participant_id))
    session.flush()
    return True


def remove(session: Session, item: Item, participant_id: UUID) -> bool:
    """Remove a claim. Returns False if there was none (DELETE is idempotent)."""
    remaining = [c for c in item.claims if c.participant_id != participant_id]
    if len(remaining) == len(item.claims):
        return False
    item.claims[:] = remaining
    session.flush()
    return True
