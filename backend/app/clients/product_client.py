"""Independent HTTP contract; never imports Product ORM or product_app."""
from decimal import Decimal
from typing import Literal
from uuid import UUID

import httpx
from pydantic import BaseModel, Field, ValidationError


class ItemRequest(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=100)


class ReservedItem(BaseModel):
    product_id: int = Field(gt=0)
    product_name: str
    unit_price: Decimal = Field(gt=0)
    quantity: int = Field(ge=1, le=100)
    line_total: Decimal = Field(gt=0)


class Reservation(BaseModel):
    order_id: UUID
    status: Literal['reserved', 'released', 'rejected']
    items: list[ReservedItem]
    error_code: int | None = None
    error_detail: str | None = None


class ProductSnapshot(BaseModel):
    id: int
    sku: str
    name: str
    price: Decimal
    stock: int
    is_active: bool


class ProductHTTPError(Exception):
    """An explicit business/API rejection. A conflict is not always insufficient stock."""
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class ProductOutcomeUnknown(Exception):
    """Transport/server/protocol error: a mutation may already have committed."""


class ProductClient:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client

    async def _request(self, method: str, path: str, schema, **kwargs):
        try:
            response = await self.client.request(method, path, **kwargs)
        except httpx.RequestError as exc:
            raise ProductOutcomeUnknown('Product Service unreachable or request interrupted') from exc
        if response.status_code in (404, 409, 422):
            try:
                detail = str(response.json().get('detail', 'Request rejected'))
            except (ValueError, AttributeError):
                raise ProductOutcomeUnknown('Unrecognized rejection response') from None
            raise ProductHTTPError(response.status_code, detail)
        if not response.is_success:
            raise ProductOutcomeUnknown(f'Unexpected Product Service HTTP {response.status_code}')
        try:
            return schema.model_validate(response.json())
        except (ValueError, ValidationError) as exc:
            raise ProductOutcomeUnknown('Invalid Product Service response') from exc

    async def get_product(self, product_id: int) -> ProductSnapshot:
        result = await self._request('GET', f'/api/v1/products/{product_id}', ProductSnapshot)
        if result.id != product_id:
            raise ProductOutcomeUnknown('Product response ID mismatch')
        return result

    async def reserve(self, order_id: UUID, items: list[ItemRequest]) -> Reservation:
        result = await self._request('PUT', f'/internal/reservations/{order_id}', Reservation, json={'items': [i.model_dump(mode='json') for i in items]})
        if result.order_id != order_id or result.status != 'reserved':
            raise ProductOutcomeUnknown('Unexpected reservation identity or state')
        if len(result.items) != len(items) or sorted((i.product_id, i.quantity) for i in result.items) != sorted((i.product_id, i.quantity) for i in items) or any(i.line_total != i.unit_price * i.quantity for i in result.items):
            raise ProductOutcomeUnknown('Reservation contents do not match request')
        return result

    async def get_reservation(self, order_id: UUID) -> Reservation:
        result = await self._request('GET', f'/internal/reservations/{order_id}', Reservation)
        if result.order_id != order_id:
            raise ProductOutcomeUnknown('Reservation identity mismatch')
        return result

    async def release(self, order_id: UUID) -> Reservation:
        result = await self._request('POST', f'/internal/reservations/{order_id}/release', Reservation)
        if result.order_id != order_id or result.status != 'released':
            raise ProductOutcomeUnknown('Unexpected release response')
        return result
