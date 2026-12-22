import sys
import unittest
from pathlib import Path
from uuid import uuid4
from decimal import Decimal

import httpx
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import insert

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'backend'), str(ROOT / 'product-service')]
from app.clients.product_client import ItemRequest, ProductClient, ProductHTTPError, ProductOutcomeUnknown
from product_app.reservation_schemas import ReservationRequest
from product_app import models
from product_app.reservation_models import Reservation


class ReservationContracts(unittest.TestCase):
    def test_duplicates_rejected(self):
        with self.assertRaises(ValidationError):
            ReservationRequest(items=[{'product_id': 1, 'quantity': 1}] * 2)

    def test_invalid_quantities_and_extra_fields(self):
        for item in ({'product_id': 1, 'quantity': 0}, {'product_id': 1, 'quantity': 1, 'unit_price': '1.00'}):
            with self.assertRaises(ValidationError):
                ReservationRequest(items=[item])

    def test_canonical_order(self):
        request = ReservationRequest(items=[{'product_id': 2, 'quantity': 1}, {'product_id': 1, 'quantity': 2}])
        self.assertEqual(request.canonical_items(), [{'product_id': 1, 'quantity': 2}, {'product_id': 2, 'quantity': 1}])

    def test_conflict_sql(self):
        stmt = insert(Reservation).values(order_id=uuid4(), status='processing', request_items=[]).on_conflict_do_nothing(index_elements=['order_id'])
        self.assertIn('ON CONFLICT (order_id) DO NOTHING', str(stmt.compile(dialect=postgresql.dialect())))


class ClientContracts(unittest.IsolatedAsyncioTestCase):
    async def test_success_and_decimal(self):
        oid = uuid4()
        def handler(request):
            self.assertEqual(request.method, 'PUT')
            self.assertEqual(request.url.path, f'/internal/reservations/{oid}')
            return httpx.Response(200, json={'order_id': str(oid), 'status': 'reserved', 'items': [{'product_id': 1, 'product_name': 'Mouse', 'unit_price': '500.00', 'quantity': 2, 'line_total': '1000.00'}]})
        async with httpx.AsyncClient(base_url='http://product-service:8000', transport=httpx.MockTransport(handler)) as http:
            result = await ProductClient(http).reserve(oid, [ItemRequest(product_id=1, quantity=2)])
        self.assertEqual(result.items[0].line_total, Decimal('1000.00'))

    async def test_rejection(self):
        async with httpx.AsyncClient(base_url='http://product-service:8000', transport=httpx.MockTransport(lambda r: httpx.Response(409, json={'detail': 'Insufficient stock'}))) as http:
            with self.assertRaises(ProductHTTPError) as ctx:
                await ProductClient(http).reserve(uuid4(), [ItemRequest(product_id=1, quantity=2)])
            self.assertEqual(ctx.exception.status_code, 409)

    async def test_timeout_unknown(self):
        def handler(request):
            raise httpx.ReadTimeout('response lost', request=request)
        async with httpx.AsyncClient(base_url='http://product-service:8000', transport=httpx.MockTransport(handler)) as http:
            with self.assertRaises(ProductOutcomeUnknown):
                await ProductClient(http).reserve(uuid4(), [ItemRequest(product_id=1, quantity=2)])

    async def test_server_error_unknown(self):
        async with httpx.AsyncClient(base_url='http://product-service:8000', transport=httpx.MockTransport(lambda r: httpx.Response(503))) as http:
            with self.assertRaises(ProductOutcomeUnknown):
                await ProductClient(http).release(uuid4())

    async def test_invalid_response_unknown(self):
        async with httpx.AsyncClient(base_url='http://product-service:8000', transport=httpx.MockTransport(lambda r: httpx.Response(200, json={'unexpected': 'value'}))) as http:
            with self.assertRaises(ProductOutcomeUnknown):
                await ProductClient(http).get_reservation(uuid4())

    async def test_wrong_reservation_identity_unknown(self):
        async with httpx.AsyncClient(base_url='http://product-service:8000', transport=httpx.MockTransport(lambda r: httpx.Response(200, json={'order_id': str(uuid4()), 'status': 'released', 'items': []}))) as http:
            with self.assertRaises(ProductOutcomeUnknown):
                await ProductClient(http).release(uuid4())

    async def test_wrong_items_unknown(self):
        oid = uuid4()
        async with httpx.AsyncClient(base_url='http://product-service:8000', transport=httpx.MockTransport(lambda r: httpx.Response(200, json={'order_id': str(oid), 'status': 'reserved', 'items': []}))) as http:
            with self.assertRaises(ProductOutcomeUnknown):
                await ProductClient(http).reserve(oid, [ItemRequest(product_id=1, quantity=2)])
