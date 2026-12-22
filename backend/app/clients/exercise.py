"""Live lab exercise. Run inside the Stage 3 order-service container only."""
import asyncio
import os
from uuid import uuid4
from decimal import Decimal

import httpx

from app.clients.product_client import ItemRequest, ProductClient, ProductHTTPError


async def expect_rejected(awaitable, code):
    try:
        await awaitable
    except ProductHTTPError as exc:
        assert exc.status_code == code, exc
    else:
        raise AssertionError(f'Expected HTTP {code}')


async def main():
    async with httpx.AsyncClient(base_url=os.environ['PRODUCT_SERVICE_URL'], timeout=httpx.Timeout(10.0, connect=2.0), trust_env=False) as http:
        client = ProductClient(http)

        async def make_product(stock):
            res = await http.post('/api/v1/products', json={'sku': 'S3-' + uuid4().hex[:15], 'name': 'Lab Mouse', 'price': '500.00', 'stock': stock})
            res.raise_for_status()
            return res.json()['id']

        pid = await make_product(10)
        oid = uuid4()
        items = [ItemRequest(product_id=pid, quantity=2)]
        # Concurrent identical requests: only one deduction.
        first, replay = await asyncio.gather(client.reserve(oid, items), client.reserve(oid, items))
        assert first == replay and first.items[0].line_total == Decimal('1000.00')
        assert (await client.get_product(pid)).stock == 8
        assert (await client.get_reservation(oid)) == first
        await expect_rejected(client.reserve(oid, [ItemRequest(product_id=pid, quantity=3)]), 409)
        assert (await client.get_product(pid)).stock == 8
        await asyncio.gather(client.release(oid), client.release(oid))
        assert (await client.get_product(pid)).stock == 10
        await expect_rejected(client.reserve(oid, items), 409)
        print('PASS: concurrent replay, price snapshots, conflicting payload and idempotent release')

        # Release arriving first creates a terminal tombstone.
        tombstone = uuid4()
        await client.release(tombstone)
        await expect_rejected(client.reserve(tombstone, items), 409)
        assert (await client.get_product(pid)).stock == 10
        print('PASS: delayed reserve after release cannot deduct stock')

        # All-or-nothing multi-item reservation and durable rejection.
        scarce = await make_product(1)
        rejected = uuid4()
        both = items + [ItemRequest(product_id=scarce, quantity=2)]
        await expect_rejected(client.reserve(rejected, both), 409)
        assert (await client.get_reservation(rejected)).status == 'rejected'
        await expect_rejected(client.reserve(rejected, list(reversed(both))), 409)
        assert (await client.get_product(pid)).stock == 10
        assert (await client.get_product(scarce)).stock == 1
        print('PASS: multi-item rejection leaves all stock unchanged; rejection replayed')

        # Different orders compete for last unit.
        ids = [uuid4(), uuid4()]
        results = await asyncio.gather(*(client.reserve(i, [ItemRequest(product_id=scarce, quantity=1)]) for i in ids), return_exceptions=True)
        winners = [i for i, r in zip(ids, results) if not isinstance(r, BaseException)]
        losers = [r for r in results if isinstance(r, ProductHTTPError) and r.status_code == 409]
        assert len(winners) == len(losers) == 1, results
        assert (await client.get_product(scarce)).stock == 0
        await client.release(winners[0])
        assert (await client.get_product(scarce)).stock == 1
        print('PASS: concurrent orders cannot oversell last unit')
        print('Lab demo products and reservation history retained; no real orders were created.')


if __name__ == '__main__':
    asyncio.run(main())
