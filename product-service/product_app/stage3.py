"""Separate entrypoint: reservation endpoints are not registered in Stage 1/2."""
from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from product_app.api import products, reservations
from product_app.core.config import settings
from product_app.db.session import get_db

if make_url(settings.database_url).database != 'products':
    raise RuntimeError('Stage 3 requires the isolated products database')

app = FastAPI(title='OrderFlow Product Service — Stage 3 Lab')
app.include_router(products.router, prefix='/api/v1')
app.include_router(reservations.router)


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.get('/ready')
async def ready(db: Annotated[AsyncSession, Depends(get_db)]):
    await db.execute(text('SELECT 1 FROM products LIMIT 1'))
    await db.execute(text('SELECT 1 FROM reservations LIMIT 1'))
    await db.execute(text('SELECT 1 FROM reservation_items LIMIT 1'))
    return {'status': 'ready'}
