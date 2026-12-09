"""Per-person totals and settle-up transfers. Computed on each request, never stored."""

from sqlalchemy.orm import Session

from app.domain.settlement import settle
from app.domain.split import Item as SplitItem
from app.domain.split import compute_split
from app.schemas.split import AmountsOut, PersonSplitOut, SplitOut, TransferOut
from app.services.bills import load_bill


def get_split(session: Session, share_token: str) -> SplitOut:
    bill = load_bill(session, share_token)
    participants = bill.participants  # in the order the organizer added them

    split = compute_split(
        items=[SplitItem(item.id, item.price_cents) for item in bill.items],
        participant_ids=[p.id for p in participants],
        claims=[(c.item_id, c.participant_id) for item in bill.items for c in item.claims],
        tax_cents=bill.tax_cents,
        tip_cents=bill.tip_cents,
    )

    # Settle-up only makes sense once everything is claimed and the payments cover the
    # bill (ARCHITECTURE.md section 7, rule 6). Payers are set in build step 7.
    total_paid = sum(p.paid_cents for p in participants)
    settle_up_ready = split.is_fully_claimed and total_paid == bill.total_cents
    transfers = (
        settle({p.id: p.paid_cents - split.shares[p.id].total_cents for p in participants})
        if settle_up_ready
        else []
    )

    return SplitOut(
        version=bill.version,
        currency=bill.currency,
        people=[
            PersonSplitOut(
                participant_id=p.id,
                display_name=p.display_name,
                paid_cents=p.paid_cents,
                items_cents=split.shares[p.id].items_cents,
                tax_cents=split.shares[p.id].tax_cents,
                tip_cents=split.shares[p.id].tip_cents,
                total_cents=split.shares[p.id].total_cents,
            )
            for p in participants
        ],
        unclaimed=AmountsOut(
            items_cents=split.unclaimed.items_cents,
            tax_cents=split.unclaimed.tax_cents,
            tip_cents=split.unclaimed.tip_cents,
            total_cents=split.unclaimed.total_cents,
        ),
        is_fully_claimed=split.is_fully_claimed,
        settle_up_ready=settle_up_ready,
        transfers=[
            TransferOut(
                from_participant_id=t.from_id,
                to_participant_id=t.to_id,
                amount_cents=t.amount_cents,
            )
            for t in transfers
        ],
    )
