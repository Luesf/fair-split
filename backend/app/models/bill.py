import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.bill import BillStatus
from app.models.base import Base


class Bill(Base):
    __tablename__ = "bills"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'locked')", name="status"),
        CheckConstraint(
            "subtotal_cents >= 0 AND tax_cents >= 0 AND tip_cents >= 0 AND total_cents >= 0",
            name="amounts_not_negative",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    share_token: Mapped[str] = mapped_column(Text, unique=True)
    admin_token_hash: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    currency: Mapped[str] = mapped_column(String(3))
    subtotal_cents: Mapped[int] = mapped_column(BigInteger)
    tax_cents: Mapped[int] = mapped_column(BigInteger)
    tip_cents: Mapped[int] = mapped_column(BigInteger)
    total_cents: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(Text, default=BillStatus.OPEN)
    # Increased on every change, so clients can tell whether anything changed (ETag, step 6).
    version: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    # passive_deletes: the database's ON DELETE CASCADE removes child rows.
    items: Mapped[list["Item"]] = relationship(
        back_populates="bill",
        order_by="Item.position",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    participants: Mapped[list["Participant"]] = relationship(
        back_populates="bill",
        order_by="Participant.position",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Item(Base):
    __tablename__ = "items"
    __table_args__ = (CheckConstraint("price_cents >= 0", name="price_not_negative"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    bill_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("bills.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(Text)
    price_cents: Mapped[int] = mapped_column(BigInteger)
    position: Mapped[int]

    bill: Mapped[Bill] = relationship(back_populates="items")
    claims: Mapped[list["Claim"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)


class Participant(Base):
    __tablename__ = "participants"
    __table_args__ = (
        CheckConstraint("paid_cents >= 0", name="paid_not_negative"),
        # Names are unique per bill regardless of case: "Ana" and "ana" are the same person.
        Index(
            "uq_participants_bill_id_display_name",
            "bill_id",
            text("lower(display_name)"),
            unique=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    bill_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("bills.id", ondelete="CASCADE"))
    display_name: Mapped[str] = mapped_column(Text)
    # Set when someone picks this name; cleared when the organizer releases it.
    token_hash: Mapped[str | None] = mapped_column(Text)
    position: Mapped[int]
    paid_cents: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    bill: Mapped[Bill] = relationship(back_populates="participants")

    @property
    def is_picked(self) -> bool:
        return self.token_hash is not None


class Claim(Base):
    __tablename__ = "claims"

    item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("items.id", ondelete="CASCADE"), primary_key=True
    )
    participant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("participants.id", ondelete="CASCADE"), primary_key=True, index=True
    )
