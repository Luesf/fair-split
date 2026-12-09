from sqlalchemy.orm import Session

from app.models import Bill, Participant


def add(session: Session, bill: Bill, participant: Participant) -> None:
    bill.participants.append(participant)
    session.flush()


def delete(session: Session, bill: Bill, participant: Participant) -> None:
    # Remove the claims through the ORM first, then the participant. Letting the database
    # cascade delete claims the ORM still has loaded would make it delete them twice.
    for item in bill.items:
        item.claims[:] = [c for c in item.claims if c.participant_id != participant.id]
    session.flush()
    bill.participants.remove(participant)
    session.flush()
