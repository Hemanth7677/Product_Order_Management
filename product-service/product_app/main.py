from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from product_app.api.products import router
from product_app.db.session import get_db

app = FastAPI(title="OrderFlow Product Service", version="1.0.0")
app.include_router(router, prefix="/api/v1")


@app.get("/health", tags=["Operations"])
def health():
    return {"status": "ok"}


@app.get("/ready", tags=["Operations"])
async def ready(db: Annotated[AsyncSession, Depends(get_db)]):
    await db.execute(text("SELECT 1 FROM products LIMIT 1"))
    return {"status": "ready"}
