from uuid import UUID

from sqlalchemy import delete as sql_delete
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Bill, Item


def get_by_share_token(
    session: Session, share_token: str, *, for_update: bool = False
) -> Bill | None:
    """Load a bill with its items, claims and participants.

    for_update locks the bill row until the transaction ends, so concurrent writes to the
    same bill happen one after another and every change gets its own version number.
    """
    statement = (
        select(Bill)
        .where(Bill.share_token == share_token)
        .options(
            selectinload(Bill.items).selectinload(Item.claims),
            selectinload(Bill.participants),
        )
    )
    if for_update:
        statement = statement.with_for_update().execution_options(populate_existing=True)
    return session.scalars(statement).one_or_none()


def add(session: Session, bill: Bill) -> None:
    session.add(bill)


def delete(session: Session, bill_id: UUID) -> None:
    # A single DELETE; the database removes items, people and claims (ON DELETE CASCADE).
    session.execute(sql_delete(Bill).where(Bill.id == bill_id))
