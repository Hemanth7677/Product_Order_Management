from app.main import app as order_app
from product_app.main import app as product_app


def test_route_ownership():
    orders = order_app.openapi()["paths"]
    products = product_app.openapi()["paths"]
    assert "/api/v1/orders" in orders
    assert "/api/v1/products" not in orders
    assert "/api/v1/products" in products
    assert "/api/v1/orders" not in products
