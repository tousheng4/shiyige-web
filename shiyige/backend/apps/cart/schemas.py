from uuid import UUID

from pydantic import BaseModel, Field


class CartItemCreate(BaseModel):
    product_id: UUID
    quantity: int = Field(default=1, ge=1)


class CartItemUpdate(BaseModel):
    quantity: int = Field(..., ge=1)


class CartItemProductInfo(BaseModel):
    """购物车商品简要信息，避免循环导入"""
    id: UUID
    name: str
    price: float
    images: list[str]
    stock: int

    model_config = {"from_attributes": True}


class CartItemResponse(BaseModel):
    id: UUID
    product_id: UUID
    quantity: int
    product: CartItemProductInfo | None = None

    model_config = {"from_attributes": True}


class CartResponse(BaseModel):
    id: UUID
    items: list[CartItemResponse]

    model_config = {"from_attributes": True}
