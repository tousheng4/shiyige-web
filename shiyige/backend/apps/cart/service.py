from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from apps.cart.models import Cart, CartItem
from apps.cart.schemas import CartItemCreate, CartItemUpdate
from apps.products.models import Product
from core.errors import ValidationError


async def get_or_create_cart(session: AsyncSession, user_id: UUID) -> Cart:
    stmt = select(Cart).where(Cart.user_id == user_id)
    result = await session.execute(stmt)
    cart = result.scalar_one_or_none()
    if not cart:
        cart = Cart(user_id=user_id)
        session.add(cart)
        await session.flush()
    return cart


async def get_cart_with_items(session: AsyncSession, user_id: UUID) -> Cart | None:
    stmt = (
        select(Cart)
        .where(Cart.user_id == user_id)
        .options(selectinload(Cart.items).selectinload(CartItem.product))
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def add_item(session: AsyncSession, user_id: UUID, data: CartItemCreate) -> CartItem:
    cart = await get_or_create_cart(session, user_id)

    # 检查商品是否存在
    product_stmt = select(Product).where(Product.id == data.product_id)
    product_result = await session.execute(product_stmt)
    product = product_result.scalar_one_or_none()
    if not product or not product.is_active:
        raise ValidationError("商品不存在或已下架")

    if product.stock < data.quantity:
        raise ValidationError("库存不足")

    # 检查是否已存在
    item_stmt = (
        select(CartItem)
        .where(CartItem.cart_id == cart.id, CartItem.product_id == data.product_id)
        .options(selectinload(CartItem.product))
    )
    item_result = await session.execute(item_stmt)
    existing = item_result.scalar_one_or_none()
    if existing:
        existing.quantity += data.quantity
        await session.flush()
        return existing

    item = CartItem(cart_id=cart.id, product_id=data.product_id, quantity=data.quantity)
    session.add(item)
    await session.flush()
    # 重新查询以加载 product 关系
    item_stmt = (
        select(CartItem)
        .where(CartItem.id == item.id)
        .options(selectinload(CartItem.product))
    )
    item_result = await session.execute(item_stmt)
    return item_result.scalar_one()


async def update_item(session: AsyncSession, user_id: UUID, item_id: UUID, data: CartItemUpdate) -> CartItem:
    cart = await get_or_create_cart(session, user_id)
    item_stmt = (
        select(CartItem)
        .where(CartItem.id == item_id, CartItem.cart_id == cart.id)
        .options(selectinload(CartItem.product))
    )
    item_result = await session.execute(item_stmt)
    item = item_result.scalar_one_or_none()
    if not item:
        raise ValidationError("购物车项不存在")

    # 检查库存
    if item.product and item.product.stock < data.quantity:
        raise ValidationError("库存不足")

    item.quantity = data.quantity
    await session.flush()
    return item


async def remove_item(session: AsyncSession, user_id: UUID, item_id: UUID) -> None:
    cart = await get_or_create_cart(session, user_id)
    stmt = delete(CartItem).where(CartItem.id == item_id, CartItem.cart_id == cart.id)
    await session.execute(stmt)
    await session.flush()


async def clear_cart(session: AsyncSession, user_id: UUID) -> None:
    cart = await get_or_create_cart(session, user_id)
    stmt = delete(CartItem).where(CartItem.cart_id == cart.id)
    await session.execute(stmt)
    await session.flush()
