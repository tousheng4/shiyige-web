from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from apps.cart.models import Cart, CartItem
from apps.cart.schemas import CartItemCreate, CartItemUpdate, CartItemResponse, CartResponse
from apps.cart import service as cart_service
from apps.users.router import get_current_user
from core.database import get_db
from core.errors import ValidationError

router = APIRouter(prefix="/cart", tags=["cart"])


@router.get("", response_model=CartResponse)
async def get_cart(
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    cart = await cart_service.get_cart_with_items(session, current_user.id)
    if not cart:
        return CartResponse(id=current_user.id, items=[])
    return CartResponse(
        id=cart.id,
        items=[CartItemResponse.model_validate(i) for i in cart.items],
    )


@router.post("/items", response_model=CartItemResponse, status_code=201)
async def add_cart_item(
    data: CartItemCreate,
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    item = await cart_service.add_item(session, current_user.id, data)
    from apps.recommend.schemas import BehaviorCreate
    from apps.recommend.models import BehaviorType
    from apps.recommend import service as recommend_service
    await recommend_service.record_behavior(
        session, current_user.id,
        BehaviorCreate(product_id=data.product_id, behavior_type=BehaviorType.CART),
    )
    return CartItemResponse.model_validate(item)


@router.put("/items/{item_id}", response_model=CartItemResponse)
async def update_cart_item(
    item_id: UUID,
    data: CartItemUpdate,
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    item = await cart_service.update_item(session, current_user.id, item_id, data)
    return CartItemResponse.model_validate(item)


@router.delete("/items/{item_id}", status_code=204)
async def remove_cart_item(
    item_id: UUID,
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    await cart_service.remove_item(session, current_user.id, item_id)
