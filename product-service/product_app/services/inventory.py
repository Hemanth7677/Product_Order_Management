"""Local ACID transactions; no calls to the Order Service."""
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from product_app.models import Product
from product_app.reservation_models import Reservation, ReservationItem
from product_app.reservation_schemas import ReservationRequest, ReservationResponse, ReservedItem


async def lock_reservation(db: AsyncSession, order_id: UUID, items: list[dict] | None, initial_status: str) -> Reservation:
    # PostgreSQL serializes concurrent attempts to claim the same primary key.
    await db.execute(insert(Reservation).values(order_id=order_id, request_items=items, status=initial_status).on_conflict_do_nothing(index_elements=['order_id']))
    return (await db.scalars(select(Reservation).where(Reservation.order_id == order_id).with_for_update())).one()


async def snapshot(db: AsyncSession, reservation: Reservation) -> ReservationResponse:
    items = (await db.scalars(select(ReservationItem).where(ReservationItem.order_id == reservation.order_id).order_by(ReservationItem.product_id))).all()
    return ReservationResponse(order_id=reservation.order_id, status=reservation.status, items=[ReservedItem.model_validate(i) for i in items], error_code=reservation.error_code, error_detail=reservation.error_detail)


async def lock_products(db: AsyncSession, ids: list[int]) -> dict[int, Product]:
    rows = (await db.scalars(select(Product).where(Product.id.in_(ids)).order_by(Product.id).with_for_update())).all()
    return {row.id: row for row in rows}


async def reserve(db: AsyncSession, order_id: UUID, request: ReservationRequest) -> ReservationResponse:
    canonical = request.canonical_items()
    async with db.begin():
        reservation = await lock_reservation(db, order_id, canonical, 'processing')
        if reservation.status == 'released':
            raise HTTPException(409, 'Reservation already released')
        if reservation.request_items != canonical:
            raise HTTPException(409, 'Order ID already used with different items')
        if reservation.status == 'processing':
            products = await lock_products(db, [i['product_id'] for i in canonical])
            # Validate every product before modifying any stock.
            for item in canonical:
                pid = item['product_id']
                product = products.get(pid)
                if product is None:
                    reservation.error_code, reservation.error_detail = 404, f'Product {pid} not found'
                elif not product.is_active:
                    reservation.error_code, reservation.error_detail = 409, f'Product {pid} inactive'
                elif product.stock < item['quantity']:
                    reservation.error_code, reservation.error_detail = 409, f'Insufficient stock for product {pid}'
                if reservation.error_code:
                    reservation.status = 'rejected'
                    break
            if reservation.status != 'rejected':
                for item in canonical:
                    product = products[item['product_id']]
                    quantity = item['quantity']
                    product.stock -= quantity
                    db.add(ReservationItem(order_id=order_id, product_id=product.id, product_name=product.name, unit_price=product.price, quantity=quantity, line_total=product.price * quantity))
                reservation.status = 'reserved'
            await db.flush()
        result = await snapshot(db, reservation)
    # Raise AFTER commit so a rejected attempt remains durable and replayable.
    if result.status == 'rejected':
        raise HTTPException(result.error_code or 409, result.error_detail or 'Reservation rejected')
    return result


async def get_reservation(db: AsyncSession, order_id: UUID) -> ReservationResponse:
    async with db.begin():
        # Lock header so status and items are read consistently with reserve/release.
        reservation = (await db.scalars(select(Reservation).where(Reservation.order_id == order_id).with_for_update(read=True))).one_or_none()
        if reservation is None:
            raise HTTPException(404, 'Reservation not found')
        return await snapshot(db, reservation)


async def release(db: AsyncSession, order_id: UUID) -> ReservationResponse:
    async with db.begin():
        # An absent reservation becomes a terminal tombstone; late PUTs cannot deduct stock.
        reservation = await lock_reservation(db, order_id, None, 'released')
        if reservation.status == 'reserved':
            saved = await snapshot(db, reservation)
            products = await lock_products(db, [item.product_id for item in saved.items])
            for item in saved.items:
                products[item.product_id].stock += item.quantity
        reservation.status = 'released'
        await db.flush()
        return await snapshot(db, reservation)
