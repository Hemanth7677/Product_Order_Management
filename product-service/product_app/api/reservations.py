from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from product_app.db.session import get_db
from product_app.reservation_schemas import ReservationRequest, ReservationResponse
from product_app.services import inventory

router = APIRouter(prefix='/internal/reservations', tags=['Internal inventory'])
DB = Annotated[AsyncSession, Depends(get_db)]


@router.put('/{order_id}', response_model=ReservationResponse)
async def reserve_inventory(order_id: UUID, request: ReservationRequest, db: DB):
    return await inventory.reserve(db, order_id, request)


@router.get('/{order_id}', response_model=ReservationResponse)
async def read_reservation(order_id: UUID, db: DB):
    return await inventory.get_reservation(db, order_id)


@router.post('/{order_id}/release', response_model=ReservationResponse)
async def release_inventory(order_id: UUID, db: DB):
    return await inventory.release(db, order_id)
