from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    name: str = Field(..., max_length=100)
    parent_id: UUID | None = None


class CategoryResponse(BaseModel):
    id: UUID
    name: str
    parent_id: UUID | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ProductCreate(BaseModel):
    name: str = Field(..., max_length=255)
    description: str | None = None
    category_id: UUID | None = None
    price: float = Field(..., gt=0)
    stock: int = Field(default=0, ge=0)
    images: list[str] | None = None
    tags: list[str] | None = None


class ProductUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    category_id: UUID | None = None
    price: float | None = None
    stock: int | None = None
    images: list[str] | None = None
    tags: list[str] | None = None
    is_active: bool | None = None


class ProductResponse(BaseModel):
    id: UUID
    name: str
    description: str | None
    category_id: UUID | None
    price: float
    stock: int
    images: list | None
    tags: list | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ProductListResponse(BaseModel):
    items: list[ProductResponse]
    total: int
    page: int
    size: int


class FavoriteProductInfo(BaseModel):
    id: UUID
    name: str
    price: float
    images: list[str]

    model_config = {"from_attributes": True}


class FavoriteResponse(BaseModel):
    id: UUID
    product_id: UUID
    created_at: datetime
    product: FavoriteProductInfo | None = None

    model_config = {"from_attributes": True}


class FavoriteCreate(BaseModel):
    product_id: UUID
