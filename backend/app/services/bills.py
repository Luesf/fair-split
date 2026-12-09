"""Bill use cases: create a bill from reviewed data, read it by share token."""

import hashlib
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.tokens import hash_token, new_token
from app.domain.bill import BillStatus
from app.domain.receipt import reconcile
from app.models import Bill, Item
from app.repositories import bills as bills_repo
from app.repositories import idempotency as idempotency_repo
from app.schemas.bill import BillCreate, BillCreated, BillOut, ItemOut
from app.schemas.participant import ClaimOut, ParticipantOut
from app.services.errors import AmountsDoNotAddUp, BillExpired, BillNotFound, IdempotencyKeyReused

BILL_LIFETIME = timedelta(days=30)
# A retry comes seconds or minutes later; after a day the stored response (which holds
# the admin token) is no longer needed (ADR 0008).
IDEMPOTENCY_KEY_LIFETIME = timedelta(hours=24)


def create_bill(session: Session, data: BillCreate, idempotency_key: str) -> BillCreated:
    """Save a reviewed bill. A retry with the same key and body returns the first response."""
    request_hash = hashlib.sha256(data.model_dump_json().encode()).hexdigest()
    now = datetime.now(UTC)

    replay = _replay(session, idempotency_key, request_hash, now)
    if replay is not None:
        return replay

    reconciliation = reconcile(
        [item.price_cents for item in data.items],
        data.subtotal_cents,
        data.tax_cents,
        data.tip_cents,
        data.total_cents,
    )
    if not reconciliation.adds_up:
        raise AmountsDoNotAddUp(
            f"Items differ from the subtotal by {reconciliation.subtotal_difference_cents} "
            f"cents, and subtotal + tax + tip differs from the total by "
            f"{reconciliation.total_difference_cents} cents."
        )

    share_token, admin_token = new_token(), new_token()
    bill = Bill(
        share_token=share_token,
        admin_token_hash=hash_token(admin_token),
        title=data.title,
        currency=data.currency,
        subtotal_cents=data.subtotal_cents,
        tax_cents=data.tax_cents,
        tip_cents=data.tip_cents,
        total_cents=data.total_cents,
        status=BillStatus.OPEN,
        version=1,
        created_at=now,
        expires_at=now + BILL_LIFETIME,
        items=[
            # claims=[] up front, so building the response does not query each item.
            Item(name=item.name, price_cents=item.price_cents, position=position, claims=[])
            for position, item in enumerate(data.items)
        ],
        participants=[],
    )
    bills_repo.add(session, bill)
    session.flush()  # assigns item ids for the response

    result = BillCreated(share_token=share_token, admin_token=admin_token, bill=bill_out(bill))
    idempotency_repo.add(session, idempotency_key, request_hash, result.model_dump(mode="json"))
    try:
        session.commit()
    except IntegrityError:
        # Another request with the same key committed first: return its response.
        session.rollback()
        replay = _replay(session, idempotency_key, request_hash, now)
        if replay is None:
            raise
        return replay
    return result


def get_bill(session: Session, share_token: str) -> BillOut:
    return bill_out(load_bill(session, share_token))


def load_bill(
    session: Session, share_token: str, *, for_update: bool = False, allow_expired: bool = False
) -> Bill:
    """Load a bill that exists and has not expired. Other services build on this."""
    bill = bills_repo.get_by_share_token(session, share_token, for_update=for_update)
    if bill is None:
        raise BillNotFound("No bill exists for this link.")
    if not allow_expired and bill.expires_at <= datetime.now(UTC):
        raise BillExpired("This bill has expired and is being deleted.")
    return bill


def mark_changed(bill: Bill) -> None:
    """Call on every change to a bill, so clients polling it see a new version."""
    bill.version += 1


def bill_out(bill: Bill) -> BillOut:
    return BillOut(
        title=bill.title,
        currency=bill.currency,
        subtotal_cents=bill.subtotal_cents,
        tax_cents=bill.tax_cents,
        tip_cents=bill.tip_cents,
        total_cents=bill.total_cents,
        status=BillStatus(bill.status),
        version=bill.version,
        created_at=bill.created_at,
        expires_at=bill.expires_at,
        items=[ItemOut.model_validate(item) for item in bill.items],
        participants=[ParticipantOut.model_validate(p) for p in bill.participants],
        claims=[
            ClaimOut(item_id=claim.item_id, participant_id=claim.participant_id)
            for item in bill.items
            for claim in item.claims
        ],
    )


def _replay(session: Session, key: str, request_hash: str, now: datetime) -> BillCreated | None:
    record = idempotency_repo.get(session, key)
    if record is None:
        return None
    if record.created_at + IDEMPOTENCY_KEY_LIFETIME <= now:
        idempotency_repo.delete(session, record)
        session.flush()
        return None
    if record.request_hash != request_hash:
        raise IdempotencyKeyReused("This Idempotency-Key was already used with a different body.")
    return BillCreated.model_validate(record.response_json)
