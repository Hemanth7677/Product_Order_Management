import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from product_app.main import app as product_app
from product_app.db.session import get_db as get_product_db

# Integration tests use an isolated PostgreSQL database, NEVER the real orders DB.
if settings.test_database_url == settings.database_url or not settings.test_database_url.endswith("/orders_test"):
    raise RuntimeError("TEST_DATABASE_URL must point to the separate orders_test database")


test_engine = create_async_engine(settings.test_database_url, poolclass=NullPool)
test_sessions = async_sessionmaker(test_engine, expire_on_commit=False)


async def gateway(scope, receive, send):
    path = scope["path"]
    target = product_app if path == "/api/v1/products" or path.startswith("/api/v1/products/") else app
    await target(scope, receive, send)


@pytest_asyncio.fixture
async def client():
    # Reset only the isolated TEST database before each test.
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async def override_get_db():
        async with test_sessions() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    product_app.dependency_overrides[get_product_db] = override_get_db
    try:
        async with AsyncClient(transport=ASGITransport(app=gateway), base_url="http://testserver") as http:
            yield http
    finally:
        app.dependency_overrides.clear()
        product_app.dependency_overrides.clear()
