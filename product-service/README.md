# Product Service — Stage 1

An independent FastAPI app in `product_app`. It exposes product create/list/detail endpoints and health/readiness. The Product table still belongs to the shared schema whose migrations are run by the transitional Order Service. No independent migrations or inventory reservation endpoints yet. Do not run create_all or independently alter the shared table. See the root README.
