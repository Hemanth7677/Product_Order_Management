from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends
from typing import Annotated

from app.api.routes import orders
from app.db.session import get_db

app = FastAPI(
    title="OrderFlow Order Service (Stage 1)",
    description="Orders and transactional stock changes during extraction",
    version="1.0.0",
)
app.include_router(orders.router, prefix="/api/v1")


@app.get("/health", tags=["Operations"])
def health():
    return {"status": "ok"}


@app.get("/ready", tags=["Operations"])
async def ready(db: Annotated[AsyncSession, Depends(get_db)]):
    await db.execute(text("SELECT 1"))
    return {"status": "ready"}
