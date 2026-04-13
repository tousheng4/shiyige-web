from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.recommend.models import UserBehavior, BehaviorType
from apps.recommend.schemas import BehaviorCreate
from apps.recommend import vector as vec_ops
from core.qdrant import qdrant_client

BEHAVIOR_WEIGHTS = {
    BehaviorType.BROWSE: 0.2,
    BehaviorType.CART: 0.5,
    BehaviorType.FAVORITE: 0.7,
    BehaviorType.PURCHASE: 1.0,
}


async def record_behavior(
    session: AsyncSession,
    user_id: UUID,
    data: BehaviorCreate,
) -> UserBehavior:
    behavior = UserBehavior(
        user_id=user_id,
        product_id=data.product_id,
        behavior_type=data.behavior_type,
    )
    session.add(behavior)
    await session.flush()
    return behavior


async def get_user_behaviors(
    session: AsyncSession,
    user_id: UUID,
    limit: int = 100,
) -> list[UserBehavior]:
    stmt = (
        select(UserBehavior)
        .where(UserBehavior.user_id == user_id)
        .order_by(UserBehavior.created_at.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars())


async def update_user_vector(session: AsyncSession, user_id: UUID) -> None:
    """根据用户行为更新 Qdrant 中的用户偏好向量"""
    behaviors = await get_user_behaviors(session, user_id, limit=200)
    if not behaviors:
        return
    text = vec_ops.generate_user_preference_text(behaviors, BEHAVIOR_WEIGHTS)
    vector = await vec_ops.generate_embedding(text)
    await vec_ops.upsert_user_vector(qdrant_client, str(user_id), vector)


async def recommend_similar(
    session: AsyncSession,
    product_id: UUID,
    limit: int = 10,
    category_id: UUID | None = None,
) -> list[str]:
    """根据商品向量召回相似商品"""
    from qdrant_client.http.exceptions import UnexpectedResponse
    try:
        results = qdrant_client.retrieve(
            collection_name=vec_ops.COLLECTION_PRODUCTS,
            ids=[str(product_id)],
            with_vectors=True,
        )
    except Exception:
        return []

    if not results:
        return []

    product_vector = results[0].vector
    similar_ids = await vec_ops.search_similar_products(
        qdrant_client,
        product_vector,
        limit=limit + 1,
        category_id=str(category_id) if category_id else None,
        exclude_ids=[str(product_id)],
    )
    return similar_ids[:limit]


async def recommend_personal(
    session: AsyncSession,
    user_id: UUID,
    limit: int = 20,
) -> list[str]:
    """为用户召回个性化推荐商品"""
    # 获取用户向量
    try:
        results = qdrant_client.retrieve(
            collection_name=vec_ops.COLLECTION_USERS,
            ids=[str(user_id)],
            with_vectors=True,
        )
    except Exception:
        return []

    if not results:
        # 用户无向量，先构建
        await update_user_vector(session, user_id)
        try:
            results = qdrant_client.retrieve(
                collection_name=vec_ops.COLLECTION_USERS,
                ids=[str(user_id)],
                with_vectors=True,
            )
        except Exception:
            return []
        if not results:
            return []

    user_vector = results[0].vector

    # 已购买的商品不再推荐
    from apps.orders.models import Order, OrderItem
    from sqlalchemy.orm import selectinload
    orders_stmt = (
        select(Order)
        .where(Order.user_id == user_id)
        .options(selectinload(Order.items))
    )
    orders_result = await session.execute(orders_stmt)
    purchased_ids = [
        str(item.product_id)
        for order in orders_result.scalars()
        for item in order.items
    ]

    return await vec_ops.search_user_recommendations(
        qdrant_client,
        user_vector,
        limit=limit,
        exclude_product_ids=purchased_ids,
    )
