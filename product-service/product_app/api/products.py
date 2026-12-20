from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from product_app.db.session import get_db
from product_app.models import Product
from product_app.schemas import ProductCreate, ProductRead

router = APIRouter(prefix="/products", tags=["Products"])
DB = Annotated[AsyncSession, Depends(get_db)]


@router.post("", response_model=ProductRead, status_code=201)
async def create_product(payload: ProductCreate, db: DB):
    # Demo catalog administration. Protect this endpoint with admin auth in production.
    product = Product(**payload.model_dump())
    db.add(product)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="SKU already exists") from exc
    await db.refresh(product)
    return product


@router.get("", response_model=list[ProductRead])
async def list_products(
    db: DB,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    result = await db.scalars(select(Product).order_by(Product.id).offset(offset).limit(limit))
    return result.all()


@router.get("/{product_id}", response_model=ProductRead)
async def get_product(product_id: int, db: DB):
    product = await db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
