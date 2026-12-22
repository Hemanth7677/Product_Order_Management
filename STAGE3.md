# Stage 3 — Inter-service communication

Stage 1 `compose.yaml` is unchanged. Stage 2 lab still migrates to `0001_products` deliberately. Stage 3 has a separate Compose project, ports and fresh volumes. No existing records are migrated. Java remains absent.

## Git

Start from the completed Stage 2 branch (or main after merge). Create `feature/stage-3-inter-service-communication`. Apply the four provided patches sequentially using `git apply --check` then `git apply`, review and commit each. The patch archive README has exact commands.

## Run

From the repository root:

```sh
docker compose -f compose.stage3.yaml up -d --build --wait product-service order-service
docker compose -f compose.stage3.yaml ps -a
docker compose -f compose.stage3.yaml exec -T order-service python -m app.clients.exercise
```

Product Swagger: http://localhost:8004/docs. Order lab Swagger: http://localhost:8005/docs. Product DB: localhost:5437 (`products`/`products`, DB `products`). Order DB: localhost:5438 (`order_app`/`order_app`, DB `orderflow_orders`). Both are PostgreSQL 17. Only the app containers share `service-net`; each database is on its own network. Published ports and passwords are development-only. Internal endpoints have no authentication; do not expose this lab publicly. No frontend or public order mutation endpoint is added to the lab. Use Stage 1 for the existing UI and actual order operations.

Create a product using Product Swagger. Use its returned ID in GET `http://localhost:8005/lab/products/{id}`. Observe product-service logs. This is a read-only preview, not a guaranteed price quote. The live exercise uses fresh UUIDs and SKUs and makes internal reservation requests from the Order Service container; it leaves demo records. It does not create actual orders. Release reservations created manually to restore inventory. Unknown release IDs create durable tombstones so a late reserve cannot deduct inventory.

## Contract

PUT `/internal/reservations/{order_id}` with `{"items":[{"product_id":1,"quantity":2}]}` returns 200 and durable price snapshots; same ID and same items returns original result, changed items return 409. GET returns reservation status and items (404 if absent). POST `/{order_id}/release` on that prefix restores stock once and returns released. Business rejection is stored and replayed; malformed requests fail validation before a reservation exists. A released reservation cannot be reopened. Processing is transient inside the transaction. UUID denotes a future order ID, not a cross-database FK. This API assumes PostgreSQL READ COMMITTED (default). Do not use reservations as stand-alone real orders. A timeout or 5xx leaves outcome unknown; retry with the same ID and identical input or query the reservation. A 409 alone does not identify the cause. No automatic retries yet, no saga or recovery worker, no reservation expiration.

## Tests

`python -m pip install -r backend/requirements.txt` then `python -m unittest discover -s tests -v` from root. These tests are offline; actual PostgreSQL concurrency is tested by the live exercise and CI workflow. To test a temporary service failure: `docker compose -f compose.stage3.yaml stop product-service`; GET the Order lab product preview and expect 503 while Order `/ready` still checks its own DB. Start the product service again. `docker compose -f compose.stage3.yaml down` preserves lab data. Do not add `-v` unless you deliberately want to delete the Stage 3 volumes.

Stage 4 will persist pending orders and original request keys, coordinate reservation/confirmation/cancellation with Saga transitions and crash recovery, then enable real order traffic on independent databases. Stage 3 intentionally does not switch the React gateway.
