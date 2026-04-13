from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from apps.products.models import Product
from apps.products.schemas import (
    CategoryCreate,
    CategoryResponse,
    ProductCreate,
    ProductResponse,
    ProductListResponse,
    FavoriteResponse,
    FavoriteCreate,
)
from apps.products import service as product_service
from apps.users.router import get_current_user, get_optional_user
from core.database import get_db
from core.errors import NotFoundError

router = APIRouter(prefix="/products", tags=["products"])


@router.get("/categories", response_model=list[CategoryResponse])
async def list_categories(session: AsyncSession = Depends(get_db)):
    categories = await product_service.get_categories(session)
    return [CategoryResponse.model_validate(c) for c in categories]


@router.get("", response_model=ProductListResponse)
async def list_products(
    category: UUID | None = Query(None),
    keyword: str | None = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=500),
    session: AsyncSession = Depends(get_db),
):
    products, total = await product_service.get_products(
        session, category_id=category, keyword=keyword, page=page, size=size
    )
    return ProductListResponse(
        items=[ProductResponse.model_validate(p) for p in products],
        total=total,
        page=page,
        size=size,
    )


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: UUID,
    session: AsyncSession = Depends(get_db),
    current_user=Depends(get_optional_user),
):
    product = await product_service.get_product_by_id(session, product_id)
    if not product:
        raise NotFoundError("商品不存在")
    if current_user:
        from apps.recommend.schemas import BehaviorCreate
        from apps.recommend.models import BehaviorType
        from apps.recommend import service as recommend_service
        await recommend_service.record_behavior(
            session, current_user.id,
            BehaviorCreate(product_id=product_id, behavior_type=BehaviorType.BROWSE),
        )
    return ProductResponse.model_validate(product)


@router.post("", response_model=ProductResponse, status_code=201)
async def create_product(
    data: ProductCreate,
    session: AsyncSession = Depends(get_db),
):
    product = await product_service.create_product(session, data)
    return ProductResponse.model_validate(product)


@router.post("/categories", response_model=CategoryResponse, status_code=201)
async def create_category(
    data: CategoryCreate,
    session: AsyncSession = Depends(get_db),
):
    category = await product_service.create_category(session, data)
    return CategoryResponse.model_validate(category)


# favorites
favorites_router = APIRouter(prefix="/favorites", tags=["favorites"])


@favorites_router.post("", response_model=FavoriteResponse, status_code=201)
async def add_favorite(
    data: FavoriteCreate,
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    product = await product_service.get_product_by_id(session, data.product_id)
    if not product:
        raise NotFoundError("商品不存在")
    favorite = await product_service.add_favorite(session, current_user.id, data.product_id)
    from apps.recommend.schemas import BehaviorCreate
    from apps.recommend.models import BehaviorType
    from apps.recommend import service as recommend_service
    await recommend_service.record_behavior(
        session, current_user.id,
        BehaviorCreate(product_id=data.product_id, behavior_type=BehaviorType.FAVORITE),
    )
    return FavoriteResponse.model_validate(favorite)


@favorites_router.delete("/{product_id}", status_code=204)
async def remove_favorite(
    product_id: UUID,
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    removed = await product_service.remove_favorite(session, current_user.id, product_id)
    if not removed:
        raise NotFoundError("收藏记录不存在")


@favorites_router.get("", response_model=list[FavoriteResponse])
async def list_favorites(
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    favorites = await product_service.get_user_favorites(session, current_user.id)
    return [FavoriteResponse.model_validate(f) for f in favorites]
