# Stage 2 — database decomposition rehearsal

Branch: `feature/stage-2-database-decomposition`. Start from the Stage 1 archive. This checkpoint adds separate database schemas, migration histories and an isolated lab. It does **not** cut over order writes. Stage 1 `compose.yaml`, order routes, legacy models and transactional logic remain operational. No Java, RabbitMQ, Redis or Celery are added. Existing data is not copied to the lab.

## Run the original app (unchanged)

```sh
docker compose up -d --build
python3 scripts/smoke_test.py
```

## Run the isolated database lab (separate Compose file/project/volumes)

```sh
docker compose -f compose.stage2.yaml run --rm --build order-migrate
docker compose -f compose.stage2.yaml up -d --build --wait product-service
docker compose -f compose.stage2.yaml ps -a
python3 scripts/check_stage2.py
```

The order migration job is deliberately run without starting an Order API. Product migration completes before the isolated Product API starts. Visit http://localhost:8003/docs; this is a separate catalog, not the one in the existing React app. Product DB host port 5435, order DB host port 5436. Credentials in Compose are local demo credentials only. The two lab networks are separate; only the appropriate migration job and product API can reach their respective database over Compose networking. Published DB ports remain accessible locally. No order creation against the isolated databases is enabled until reservation and recovery support exists.

Inspect the databases:

```sh
docker compose -f compose.stage2.yaml exec product-db psql -U products -d products -c '\dt'
docker compose -f compose.stage2.yaml exec order-db psql -U order_app -d orderflow_orders -c '\dt'
docker compose -f compose.stage2.yaml exec order-db psql -U order_app -d orderflow_orders -c '\d order_items'
```

Expected: product DB `products`, order DB `orders` and `order_items`; both also have `alembic_version`. The `order_items.order_id` FK remains, but `product_id` is an external reference. The lab uses fresh named volumes, no migration of old data, and no cross-database queries. Do not manually change the original DATABASE_URL to point at the new databases.

Stop the lab without deleting data:

```sh
docker compose -f compose.stage2.yaml down
```

## Offline checks

With a Python virtual environment active and `backend/requirements.txt` installed:

```sh
python -m unittest discover -s tests -v
```

Inspect offline SQL without touching a database:

```sh
(cd product-service && PRODUCT_DATABASE_URL=postgresql+asyncpg://products:products@localhost:5435/products alembic upgrade head --sql)
(cd backend && ORDER_DATABASE_URL=postgresql+asyncpg://order_app:order_app@localhost:5436/orderflow_orders alembic -c alembic.split.ini upgrade head --sql)
```

Explicit migration variables and target database names guard against accidentally targeting the old `orders` database; they are not a substitute for correct host/credential configuration. The legacy history `backend/migrations/` stays unchanged. Never run these new initial migrations on an existing populated schema. The eventual cutover will require a data migration, preserving IDs, historical snapshots, stock, and reservation state for existing orders.

## Git workflow

Create the branch from your committed Stage 1 baseline, apply patches in order (or implement the changes manually), verify the diff, and commit each checkpoint. The provided patch series is optional; it assumes the unchanged Stage 1 source. Never copy `.git` from another repository. Push with `git push -u origin feature/stage-2-database-decomposition`, then open a pull request to the repository's default branch. Do not commit credentials or force-push. The CI job runs schema checks and live lab checks; no CI run has been observed in this delivery.

## Next stage

Implement reservation/release endpoints and HTTPX client, followed by durable pending orders, idempotency, compensation and recovery. Only then enable order traffic against the isolated database and migrate existing records. For Stage 2, the migration rehearses schemas only, not production data or a finished distributed workflow.
