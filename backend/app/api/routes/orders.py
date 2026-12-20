import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models import Order
from app.schemas import OrderCreate, OrderRead
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["Orders"])
DB = Annotated[AsyncSession, Depends(get_db)]


@router.post("", response_model=OrderRead, status_code=201)
async def create_order(payload: OrderCreate, db: DB):
    return await order_service.create_order(db, payload)


@router.get("", response_model=list[OrderRead])
async def list_orders(
    db: DB,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    result = await db.scalars(
        select(Order)
        .options(selectinload(Order.items))
        .order_by(Order.created_at.desc(), Order.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return result.all()


@router.get("/{order_id}", response_model=OrderRead)
async def get_order(order_id: uuid.UUID, db: DB):
    return await order_service.get_order(db, order_id)


@router.post("/{order_id}/cancel", response_model=OrderRead)
async def cancel_order(order_id: uuid.UUID, db: DB):
    return await order_service.cancel_order(db, order_id)
