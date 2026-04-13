from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from apps.orders import service as order_service
from apps.orders.schemas import OrderCreate, OrderResponse, OrderListResponse
from apps.users.router import get_current_user
from core.database import get_db

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderResponse, status_code=201)
async def create_order(
    data: OrderCreate,
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    order = await order_service.create_order(session, current_user.id, data)
    return OrderResponse.model_validate(order)


@router.get("", response_model=OrderListResponse)
async def list_orders(
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    orders = await order_service.get_orders(session, current_user.id)
    return OrderListResponse(
        items=[OrderResponse.model_validate(o) for o in orders],
        total=len(orders),
    )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    order = await order_service.get_order_by_id(session, current_user.id, order_id)
    return OrderResponse.model_validate(order)
