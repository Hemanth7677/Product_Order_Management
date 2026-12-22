"""Read-only Order Service lab. Real order writes remain on Stage 1 until Stage 4."""
from contextlib import asynccontextmanager
from typing import Annotated
import os

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.product_client import ProductClient, ProductHTTPError, ProductOutcomeUnknown, ProductSnapshot
from app.core.config import settings
from app.db.session import get_db, engine

if make_url(settings.database_url).database != 'orderflow_orders':
    raise RuntimeError('Stage 3 requires the isolated orderflow_orders database')


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(base_url=os.environ['PRODUCT_SERVICE_URL'], timeout=httpx.Timeout(5.0, connect=2.0), trust_env=False) as client:
        app.state.product_client = ProductClient(client)
        try:
            yield
        finally:
            await engine.dispose()


app = FastAPI(title='OrderFlow Order Service — Stage 3 Lab', lifespan=lifespan)


def get_product_client(request: Request) -> ProductClient:
    return request.app.state.product_client


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.get('/ready')
async def ready(db: Annotated[AsyncSession, Depends(get_db)]):
    await db.execute(text('SELECT 1 FROM orders LIMIT 1'))
    await db.execute(text('SELECT 1 FROM order_items LIMIT 1'))
    return {'status': 'ready'}


@app.get('/lab/products/{product_id}', response_model=ProductSnapshot)
async def product_preview(product_id: int, client: Annotated[ProductClient, Depends(get_product_client)]):
    try:
        return await client.get_product(product_id)
    except ProductHTTPError as exc:
        raise HTTPException(exc.status_code, exc.detail) from exc
    except ProductOutcomeUnknown as exc:
        raise HTTPException(503, 'Product Service unavailable or invalid response') from exc
