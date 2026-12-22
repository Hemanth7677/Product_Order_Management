"""Product-owned, durable inventory reservation records."""
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from product_app.db.base import Base


class Reservation(Base):
    __tablename__ = 'reservations'
    __table_args__ = (CheckConstraint("status IN ('processing', 'reserved', 'rejected', 'released')", name='ck_reservation_status'),)

    order_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    # Canonical sorted input; NULL only for release-before-reserve tombstones.
    request_items: Mapped[list[dict] | None] = mapped_column(JSONB(none_as_null=True), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    error_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_detail: Mapped[str | None] = mapped_column(String(250), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ReservationItem(Base):
    __tablename__ = 'reservation_items'
    __table_args__ = (
        CheckConstraint('quantity > 0', name='ck_reservation_quantity_positive'),
        CheckConstraint('unit_price > 0', name='ck_reservation_price_positive'),
        CheckConstraint('line_total = unit_price * quantity', name='ck_reservation_line_total'),
    )
    order_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey('reservations.order_id', ondelete='RESTRICT'), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey('products.id', ondelete='RESTRICT'), primary_key=True)
    product_name: Mapped[str] = mapped_column(String(100), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
