"""Run after `docker compose up --build -d`: python scripts/smoke_test.py"""
import json
import urllib.error
import urllib.request
from decimal import Decimal
from uuid import uuid4

BASE = "http://127.0.0.1:3000"


def request(method, path, payload=None):
    encoded = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        BASE + path,
        data=encoded,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=12) as res:
        return res.status, json.load(res)


def main():
    _, health = request("GET", "/ready")
    assert health["status"] == "ready"

    _, product_health = request("GET", "/ready/products")
    assert product_health["status"] == "ready"

    sku = "TEST-" + uuid4().hex[:10].upper()
    status, product = request("POST", "/api/v1/products", {
        "sku": sku, "name": "Smoke Test Mouse", "price": "500.00", "stock": 5,
    })
    assert status == 201

    status, order = request("POST", "/api/v1/orders", {
        "customer_name": "Smoke Test Customer",
        "items": [{"product_id": product["id"], "quantity": 2}],
        "coupon_code": "SAVE10",
    })
    assert status == 201
    assert Decimal(order["total"]) == Decimal("900.00"), order

    _, remaining = request("GET", f"/api/v1/products/{product['id']}")
    assert remaining["stock"] == 3, remaining

    _, cancelled = request("POST", f"/api/v1/orders/{order['id']}/cancel")
    assert cancelled["status"] == "cancelled"
    _, restored = request("GET", f"/api/v1/products/{product['id']}")
    assert restored["stock"] == 5, restored
    print("PASS: readiness → create product → order total → stock reduction → cancel → stock restored")
    print("Order ID:", order["id"])
    print("Frontend: http://127.0.0.1:3000")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.URLError as exc:
        raise SystemExit(f"API unavailable at {BASE}: {exc}. Start Docker Compose first.") from exc
