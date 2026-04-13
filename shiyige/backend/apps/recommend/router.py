from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from apps.recommend import service as recommend_service
from apps.recommend.schemas import BehaviorCreate, BehaviorResponse
from apps.products.schemas import ProductResponse
from apps.products import service as product_service
from apps.users.router import get_current_user
from core.database import get_db

behavior_router = APIRouter(prefix="/behaviors", tags=["behaviors"])
recommend_router = APIRouter(prefix="/recommend", tags=["recommend"])


@behavior_router.post("", response_model=BehaviorResponse, status_code=status.HTTP_201_CREATED)
async def record_behavior(
    data: BehaviorCreate,
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    behavior = await recommend_service.record_behavior(session, current_user.id, data)
    return BehaviorResponse.model_validate(behavior)


@recommend_router.get("/personal", response_model=list[ProductResponse])
async def personal_recommendations(
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    try:
        product_ids = await recommend_service.recommend_personal(session, current_user.id)
    except Exception:
        product_ids = []
    products = []
    for pid in product_ids:
        try:
            p = await product_service.get_product_by_id(session, UUID(pid))
            if p:
                products.append(ProductResponse.model_validate(p))
        except Exception:
            continue
    return products


@recommend_router.get("/similar/{product_id}", response_model=list[ProductResponse])
async def similar_products(
    product_id: UUID,
    session: AsyncSession = Depends(get_db),
):
    try:
        product_ids = await recommend_service.recommend_similar(session, product_id)
    except Exception:
        product_ids = []
    products = []
    for pid in product_ids:
        try:
            p = await product_service.get_product_by_id(session, UUID(pid))
            if p:
                products.append(ProductResponse.model_validate(p))
        except Exception:
            continue
    return products
