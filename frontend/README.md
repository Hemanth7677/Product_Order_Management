# React + Nginx — Stage 1

The independent `orderflow-frontend:stage1` image builds React/Vite assets with Node and serves them with Nginx. Nginx proxies `/api/v1/products` to `product-service:8000`, `/api/v1/orders` to `order-service:8000`; both readiness paths are routed separately. Java invoice preview was removed by restoring the pre-Java frontend.

From the repository root: `docker compose up -d --build`, or `docker compose up -d --build --no-deps frontend` to rebuild only this service. For local Vite development start the two APIs on host ports 8001 and 8000, then `npm install` and `npm run dev` from this folder. `npm test` runs the frontend unit tests. No lockfile is present; the existing Dockerfile uses npm install as a fallback.
