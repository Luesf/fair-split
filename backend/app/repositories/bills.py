from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Bill


def get_by_share_token(session: Session, share_token: str) -> Bill | None:
    statement = (
        select(Bill).where(Bill.share_token == share_token).options(selectinload(Bill.items))
    )
    return session.scalars(statement).one_or_none()


def add(session: Session, bill: Bill) -> None:
    session.add(bill)
