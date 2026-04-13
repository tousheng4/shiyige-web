from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from apps.orders.models import OrderStatus


class OrderCreate(BaseModel):
    shipping_name: str
    shipping_phone: str
    shipping_address: str


class OrderItemProductInfo(BaseModel):
    id: UUID
    name: str
    price: float
    images: list[str]

    model_config = {"from_attributes": True}


class OrderItemResponse(BaseModel):
    id: UUID
    product_id: UUID
    quantity: int
    price: float
    product: OrderItemProductInfo | None = None

    model_config = {"from_attributes": True}


class OrderResponse(BaseModel):
    id: UUID
    status: OrderStatus
    total_price: float
    shipping_name: str | None
    shipping_phone: str | None
    shipping_address: str | None
    created_at: datetime
    items: list[OrderItemResponse]

    model_config = {"from_attributes": True}


class OrderListResponse(BaseModel):
    items: list[OrderResponse]
    total: int
