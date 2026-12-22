from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ReservationItemRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=100)


class ReservationRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    items: list[ReservationItemRequest] = Field(min_length=1, max_length=50)

    @model_validator(mode='after')
    def unique_products(self):
        ids = [item.product_id for item in self.items]
        if len(ids) != len(set(ids)):
            raise ValueError('Duplicate products are not allowed')
        return self

    def canonical_items(self) -> list[dict]:
        return [item.model_dump() for item in sorted(self.items, key=lambda item: item.product_id)]


class ReservedItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    product_id: int
    product_name: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal


class ReservationResponse(BaseModel):
    order_id: UUID
    status: Literal['reserved', 'released', 'rejected']
    items: list[ReservedItem]
    error_code: int | None = None
    error_detail: str | None = None
