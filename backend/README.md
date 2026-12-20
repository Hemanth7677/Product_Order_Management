# Order Service — transitional Stage 1

This retains the original backend directory and all order transactions and Alembic migrations. Only order routes are registered. The product ORM mapping remains because orders still change product stock in the shared database. Run from the project root via Compose; see ../README.md for testing and startup.
