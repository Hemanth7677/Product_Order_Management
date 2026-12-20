import uuid
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Order, OrderItem, OrderStatus, Product
from app.schemas import OrderCreate

# Demo server-owned coupon configuration. Replace with persisted, validated
# promotions in a real commerce application.
COUPONS = {"SAVE10": Decimal("10"), "SAVE20": Decimal("20")}
CENT = Decimal("0.01")


async def create_order(db: AsyncSession, request: OrderCreate) -> Order:
    if request.coupon_code and request.coupon_code not in COUPONS:
        raise HTTPException(status_code=422, detail="Unknown coupon code")

    discount_percent = COUPONS.get(request.coupon_code, Decimal("0"))
    requested_ids = sorted(item.product_id for item in request.items)

    # BEGIN/COMMIT covers stock deductions and order insertion atomically.
    async with db.begin():
        # PostgreSQL row locks serialize conflicting purchases.
        products = (
            await db.scalars(
                select(Product)
                .where(Product.id.in_(requested_ids))
                .order_by(Product.id)
                .with_for_update()
            )
        ).all()
        product_by_id = {product.id: product for product in products}

        order_items = []
        subtotal = Decimal("0.00")

        for requested in request.items:
            product = product_by_id.get(requested.product_id)
            if product is None:
                raise HTTPException(status_code=404, detail=f"Product {requested.product_id} not found")
            if not product.is_active:
                raise HTTPException(status_code=409, detail=f"Product {product.id} is inactive")
            if product.stock < requested.quantity:
                raise HTTPException(status_code=409, detail=f"Insufficient stock for product {product.id}")

            product.stock -= requested.quantity
            line_total = product.price * requested.quantity
            subtotal += line_total
            order_items.append(
                OrderItem(
                    product_id=product.id,
                    product_name=product.name,
                    unit_price=product.price,
                    quantity=requested.quantity,
                    line_total=line_total,
                )
            )

        discount_amount = (subtotal * discount_percent / Decimal("100")).quantize(
            CENT, rounding=ROUND_HALF_UP
        )
        order = Order(
            customer_name=request.customer_name,
            coupon_code=request.coupon_code,
            discount_percent=discount_percent,
            subtotal=subtotal,
            discount_amount=discount_amount,
            total=subtotal - discount_amount,
            status=OrderStatus.created,
            items=order_items,
        )
        db.add(order)
        await db.flush()

    return order


async def get_order(db: AsyncSession, order_id: uuid.UUID) -> Order:
    order = await db.scalar(
        select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    )
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


async def cancel_order(db: AsyncSession, order_id: uuid.UUID) -> Order:
    async with db.begin():
        order = await db.scalar(
            select(Order)
            .where(Order.id == order_id)
            .with_for_update()
            .options(selectinload(Order.items))
        )
        if order is None:
            raise HTTPException(status_code=404, detail="Order not found")
        if order.status == OrderStatus.cancelled:
            raise HTTPException(status_code=409, detail="Order is already cancelled")

        ids = sorted(item.product_id for item in order.items)
        products = (
            await db.scalars(
                select(Product)
                .where(Product.id.in_(ids))
                .order_by(Product.id)
                .with_for_update()
            )
        ).all()
        product_by_id = {product.id: product for product in products}

        for item in order.items:
            product_by_id[item.product_id].stock += item.quantity

        order.status = OrderStatus.cancelled
        await db.flush()

    return order
