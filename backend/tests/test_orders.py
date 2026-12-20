import pytest

pytestmark = pytest.mark.asyncio


async def add_product(client, *, sku="MOUSE-1", price="500.00", stock=5):
    response = await client.post(
        "/api/v1/products",
        json={"sku": sku, "name": "Wireless Mouse", "price": price, "stock": stock},
    )
    assert response.status_code == 201, response.text
    return response.json()


async def test_create_order_calculates_price_and_updates_stock(client):
    product = await add_product(client)
    response = await client.post(
        "/api/v1/orders",
        json={
            "customer_name": "Rahul Kumar",
            "items": [{"product_id": product["id"], "quantity": 2}],
            "coupon_code": "SAVE10",
        },
    )
    assert response.status_code == 201, response.text
    order = response.json()
    assert order["subtotal"] == "1000.00"
    assert order["discount_amount"] == "100.00"
    assert order["total"] == "900.00"
    assert order["items"][0]["unit_price"] == "500.00"
    assert order["status"] == "created"

    p = await client.get(f"/api/v1/products/{product['id']}")
    assert p.json()["stock"] == 3

    get_response = await client.get(f"/api/v1/orders/{order['id']}")
    assert get_response.status_code == 200
    assert get_response.json()["id"] == order["id"]


async def test_insufficient_stock_rolls_back_other_stock_deductions(client):
    first = await add_product(client, sku="MOUSE-1", stock=5)
    second = await add_product(client, sku="MOUSE-2", stock=1)
    response = await client.post(
        "/api/v1/orders",
        json={
            "customer_name": "Rahul Kumar",
            "items": [
                {"product_id": first["id"], "quantity": 2},
                {"product_id": second["id"], "quantity": 2},
            ],
        },
    )
    assert response.status_code == 409
    p = await client.get(f"/api/v1/products/{first['id']}")
    assert p.json()["stock"] == 5
    orders = await client.get("/api/v1/orders")
    assert orders.json() == []


async def test_cancel_restocks_once(client):
    product = await add_product(client)
    response = await client.post(
        "/api/v1/orders",
        json={"customer_name": "Rahul", "items": [{"product_id": product["id"], "quantity": 3}]},
    )
    order_id = response.json()["id"]

    cancelled = await client.post(f"/api/v1/orders/{order_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    again = await client.post(f"/api/v1/orders/{order_id}/cancel")
    assert again.status_code == 409
    p = await client.get(f"/api/v1/products/{product['id']}")
    assert p.json()["stock"] == 5


async def test_request_cannot_set_price_or_repeat_product(client):
    product = await add_product(client)
    extra_field = await client.post(
        "/api/v1/orders",
        json={
            "customer_name": "Rahul",
            "items": [{"product_id": product["id"], "quantity": 1, "unit_price": "0.01"}],
        },
    )
    assert extra_field.status_code == 422

    duplicate = await client.post(
        "/api/v1/orders",
        json={
            "customer_name": "Rahul",
            "items": [
                {"product_id": product["id"], "quantity": 1},
                {"product_id": product["id"], "quantity": 1},
            ],
        },
    )
    assert duplicate.status_code == 422


async def test_product_not_found_and_bad_coupon(client):
    missing = await client.post(
        "/api/v1/orders",
        json={"customer_name": "Rahul", "items": [{"product_id": 99999, "quantity": 1}]},
    )
    assert missing.status_code == 404
    invalid_coupon = await client.post(
        "/api/v1/orders",
        json={
            "customer_name": "Rahul",
            "items": [{"product_id": 99999, "quantity": 1}],
            "coupon_code": "INVALID",
        },
    )
    assert invalid_coupon.status_code == 422


async def test_duplicate_sku_and_pagination(client):
    await add_product(client)
    conflict = await client.post(
        "/api/v1/products",
        json={"sku": "MOUSE-1", "name": "Different mouse", "price": "400.00", "stock": 1},
    )
    assert conflict.status_code == 409
    products = await client.get("/api/v1/products?offset=0&limit=1")
    assert products.status_code == 200
    assert len(products.json()) == 1


async def test_two_simultaneous_orders_cannot_oversell(client):
    import asyncio

    product = await add_product(client, stock=1)
    payload = {
        "customer_name": "Rahul",
        "items": [{"product_id": product["id"], "quantity": 1}],
    }
    responses = await asyncio.gather(
        client.post("/api/v1/orders", json=payload),
        client.post("/api/v1/orders", json=payload),
    )
    assert sorted(r.status_code for r in responses) == [201, 409]
    p = await client.get(f"/api/v1/products/{product['id']}")
    assert p.json()["stock"] == 0
