# OrderFlow — Stage 1: Extract the Product API

A runnable-source learning checkpoint: React/Nginx + Product Service + Order Service + PostgreSQL. Java and invoice preview are removed. This is an intentional transitional **shared-database** architecture, not the finished database-per-service design. Both Python services currently access the original `orders` database; the Order Service still owns the migration and atomic stock updates. The Product Service independently owns public catalog HTTP endpoints only.

## Start on Docker Desktop

If the previous project is running, stop it **from its own directory** with `docker compose down` (without `-v`). This stage uses the same host ports but a different Compose project name and a fresh named volume. Old data is not migrated or deleted. Extract this ZIP and enter `orderflow-stage-1`.

```sh
docker compose up -d --build
docker compose ps
```

- React: http://localhost:3000
- Order Swagger: http://localhost:8000/docs
- Product Swagger: http://localhost:8001/docs
- PostgreSQL host port: 5433 (local development credentials `orders` / `orders`).

The database starts first, then the Order Service applies the existing Alembic migration and becomes ready. The Product Service checks that its table exists. Nginx starts after both APIs report healthy.

## Test end-to-end via the gateway

```sh
python3 scripts/smoke_test.py
```

This creates a unique product with stock 5, orders 2 using SAVE10, checks the total is 900 and stock is 3, cancels the order, then checks stock returns to 5. The script writes demo records. All requests use port 3000 through Nginx.

Create another product manually:

```sh
curl -X POST http://localhost:3000/api/v1/products \
  -H 'Content-Type: application/json' \
  -d '{"sku":"MOUSE-STAGE1","name":"Wireless Mouse","price":"500.00","stock":10}'
curl http://localhost:3000/api/v1/products
```

Use the returned product ID when creating an order in React. Direct route boundary checks:

```sh
curl -i http://localhost:8000/api/v1/products # expected 404
curl -i http://localhost:8001/api/v1/orders   # expected 404
```

View logs and exercise independent deployment:

```sh
docker compose logs -f product-service order-service
# In a second terminal:
docker compose up -d --build --no-deps product-service
```

Nginx uses Docker DNS with a 10-second cache to recover from upstream container IP changes. A short disruption during recreation remains possible.

## Tests

```sh
cd frontend && npm test && cd ..
```

For Python integration tests, start only the database with Compose, then from the root:

```sh
docker compose up -d db
# Wait until db reports healthy in docker compose ps.
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cd backend
python -m pytest -q
```

The database init script creates `orders_test` in a fresh volume. If absent, create it using `docker compose exec db psql -U orders -d orders -c 'CREATE DATABASE orders_test;'` from the root. Tests reset only that isolated test DB. The test fixture dispatches HTTP requests in-process to two distinct ASGI apps; the smoke test exercises actual network routing. CI covers the backend integration tests and frontend build/unit tests.

## Source map

- `product-service/product_app/main.py`: independent FastAPI entry point.
- `product-service/product_app/api/products.py`: moved catalog routes.
- `product-service/product_app/models.py`: mapping for products only.
- `product-service/product_app/schemas.py`: product request and response models.
- `product-service/product_app/db/session.py`: independent session factory, shared DB URL.
- `backend/app/main.py`: order API only; original folder retained for smaller diff.
- `backend/app/services/order_service.py`: original ACID order/cancellation transactions unchanged.
- `backend/migrations/`: single migration authority until database separation.
- `frontend/nginx.conf`: explicit routing to the new service names.
- `frontend/src/lib/api.js`: preserved public API paths, dual readiness check.
- `compose.yaml`: four containers, three independently tagged custom images.

## Boundaries and next stage

Product and order API processes are independent but still coupled to the same schema and database. No HTTP order-to-product calls exist yet. This avoids breaking the original order/inventory transaction while we extract the API. Stage 2 will design inventory reservation/release contracts, migrate to separate databases and coordinate transactions safely, including idempotency and durable recovery. This demo has no authentication or payment processing. Do not deploy it publicly.

## Stage 2 development

See [STAGE2.md](STAGE2.md) for the isolated database rehearsal and Git workflow. The default Compose stack remains Stage 1 until the order transaction can be safely distributed.

## Stage 3 lab

See [STAGE3.md](STAGE3.md) for the isolated HTTP communication lab and Git workflow. The original application remains available through `compose.yaml`.
