"""Organizer actions on a bill: edit items and charges, record payers, lock, delete."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.domain.receipt import reconcile
from app.models import Bill, Item
from app.repositories import bills as bills_repo
from app.schemas.bill import BillOut, BillUpdate, ItemEdit, PaymentIn
from app.services.auth import require_admin
from app.services.bills import bill_out, load_bill, mark_changed
from app.services.errors import (
    AmountsDoNotAddUp,
    InvalidEdit,
    PaymentsDoNotAddUp,
    VersionConflict,
)


def update_bill(session: Session, share_token: str, token: str | None, data: BillUpdate) -> BillOut:
    """Apply the organizer's edit. Everything is checked before anything changes."""
    bill = load_bill(session, share_token, for_update=True)
    require_admin(bill, token)
    # Optimistic concurrency: the edit must be based on what is stored now, so one
    # organizer tab cannot silently undo a change made in another.
    if data.version != bill.version:
        raise VersionConflict(
            f"The bill changed since you loaded it (version {bill.version}, "
            f"you sent {data.version}). Reload and try again."
        )

    # 1. Work out the bill as it would be after the edit, and check it.
    if data.items is not None:
        _check_item_ids(bill, data.items)
    prices = (
        [edit.price_cents for edit in data.items]
        if data.items is not None
        else [item.price_cents for item in bill.items]
    )
    subtotal = _given_or(data.subtotal_cents, bill.subtotal_cents)
    tax = _given_or(data.tax_cents, bill.tax_cents)
    tip = _given_or(data.tip_cents, bill.tip_cents)
    total = _given_or(data.total_cents, bill.total_cents)

    # The same rule as when the bill was created (ARCHITECTURE.md section 7, rule 7).
    reconciliation = reconcile(prices, subtotal, tax, tip, total)
    if not reconciliation.adds_up:
        raise AmountsDoNotAddUp(
            f"Items differ from the subtotal by {reconciliation.subtotal_difference_cents} "
            f"cents, and subtotal + tax + tip differs from the total by "
            f"{reconciliation.total_difference_cents} cents."
        )
    paid = _check_payments(bill, data.payments, total) if data.payments is not None else None
    if paid is None and total != bill.total_cents:
        # Old payments no longer cover the new total; the organizer records them again.
        paid = {}

    # 2. Apply it.
    if data.title is not None:
        bill.title = data.title
    if data.currency is not None:
        bill.currency = data.currency
    if data.items is not None:
        _replace_items(bill, data.items)
    bill.subtotal_cents, bill.tax_cents, bill.tip_cents, bill.total_cents = (
        subtotal,
        tax,
        tip,
        total,
    )
    if paid is not None:
        for participant in bill.participants:
            participant.paid_cents = paid.get(participant.id, 0)
    if data.status is not None:
        bill.status = data.status

    mark_changed(bill)
    session.commit()
    return bill_out(bill)


def delete_bill(session: Session, share_token: str, token: str | None) -> None:
    # An expired bill can still be deleted by its organizer before the cleanup does it.
    bill = load_bill(session, share_token, for_update=True, allow_expired=True)
    require_admin(bill, token)
    bills_repo.delete(session, bill.id)
    session.commit()


def _given_or(value: int | None, current: int) -> int:
    return current if value is None else value


def _check_item_ids(bill: Bill, edits: list[ItemEdit]) -> None:
    given_ids = [edit.id for edit in edits if edit.id is not None]
    if len(set(given_ids)) != len(given_ids):
        raise InvalidEdit("An item appears twice in the list.")
    if unknown := set(given_ids) - {item.id for item in bill.items}:
        raise InvalidEdit(f"{len(unknown)} item(s) are not on this bill.")


def _replace_items(bill: Bill, edits: list[ItemEdit]) -> None:
    existing = {item.id: item for item in bill.items}
    new_items: list[Item] = []
    for position, edit in enumerate(edits):
        if edit.id is None:
            item = Item(name=edit.name, price_cents=edit.price_cents, position=position, claims=[])
        else:
            item = existing[edit.id]
            item.name, item.price_cents, item.position = edit.name, edit.price_cents, position
        new_items.append(item)
    # Items left out are deleted, and their claims with them (delete-orphan cascade).
    bill.items = new_items


def _check_payments(bill: Bill, payments: list[PaymentIn], total_cents: int) -> dict[UUID, int]:
    people = {p.id for p in bill.participants}
    paid: dict[UUID, int] = {}
    for payment in payments:
        if payment.participant_id not in people:
            raise InvalidEdit("A payment names someone who is not on this bill.")
        if payment.participant_id in paid:
            raise InvalidEdit("A person appears twice in the payments.")
        paid[payment.participant_id] = payment.paid_cents

    total_paid = sum(paid.values())
    # Either clear all payments, or record payments that cover the whole bill, so that
    # settle-up balances always sum to zero (ARCHITECTURE.md section 8).
    if total_paid not in (0, total_cents):
        raise PaymentsDoNotAddUp(
            f"Payments add up to {total_paid} cents, but the bill total is {total_cents} cents."
        )
    return paid
