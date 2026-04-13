from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from apps.cart.models import Cart, CartItem
from apps.orders.models import Order, OrderItem
from apps.orders.schemas import OrderCreate
from apps.products.models import Product
from core.errors import ValidationError, NotFoundError


async def create_order(session: AsyncSession, user_id: UUID, data: OrderCreate) -> Order:
    # 获取购物车及商品
    cart_stmt = (
        select(Cart)
        .where(Cart.user_id == user_id)
        .options(selectinload(Cart.items))
    )
    cart_result = await session.execute(cart_stmt)
    cart = cart_result.scalar_one_or_none()

    if not cart or not cart.items:
        raise ValidationError("购物车为空，无法创建订单")

    # 加载所有商品，校验库存
    product_ids = [item.product_id for item in cart.items]
    products_stmt = select(Product).where(Product.id.in_(product_ids))
    products_result = await session.execute(products_stmt)
    products = {p.id: p for p in products_result.scalars()}

    total_price = 0.0
    order_items_data = []
    for cart_item in cart.items:
        product = products.get(cart_item.product_id)
        if not product or not product.is_active:
            raise ValidationError(f"商品 {cart_item.product_id} 不存在或已下架")
        if product.stock < cart_item.quantity:
            raise ValidationError(f"商品 {product.name} 库存不足")
        total_price += float(product.price) * cart_item.quantity
        order_items_data.append((product, cart_item.quantity))

    # 创建订单
    order = Order(
        user_id=user_id,
        total_price=round(total_price, 2),
        shipping_name=data.shipping_name,
        shipping_phone=data.shipping_phone,
        shipping_address=data.shipping_address,
    )
    session.add(order)
    await session.flush()

    # 创建订单项，扣减库存
    for product, quantity in order_items_data:
        order_item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=quantity,
            price=float(product.price),
        )
        session.add(order_item)
        product.stock -= quantity

    # 记录购买行为
    from apps.recommend.schemas import BehaviorCreate
    from apps.recommend.models import BehaviorType, UserBehavior
    for product, quantity in order_items_data:
        behavior = UserBehavior(
            user_id=user_id,
            product_id=product.id,
            behavior_type=BehaviorType.PURCHASE,
        )
        session.add(behavior)

    # 清空购物车
    from sqlalchemy import delete
    await session.execute(delete(CartItem).where(CartItem.cart_id == cart.id))

    await session.flush()

    # 重新加载订单含 items 和 product
    order_stmt = (
        select(Order)
        .where(Order.id == order.id)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
    )
    order_result = await session.execute(order_stmt)
    return order_result.scalar_one()


async def get_orders(session: AsyncSession, user_id: UUID) -> list[Order]:
    stmt = (
        select(Order)
        .where(Order.user_id == user_id)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
        .order_by(Order.created_at.desc())
    )
    result = await session.execute(stmt)
    return list(result.scalars())


async def get_order_by_id(session: AsyncSession, user_id: UUID, order_id: UUID) -> Order:
    stmt = (
        select(Order)
        .where(Order.id == order_id, Order.user_id == user_id)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
    )
    result = await session.execute(stmt)
    order = result.scalar_one_or_none()
    if not order:
        raise NotFoundError("订单不存在")
    return order
