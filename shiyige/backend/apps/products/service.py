from uuid import UUID

from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from apps.products.models import Category, Product, Favorite
from apps.products.schemas import CategoryCreate, ProductCreate, ProductUpdate


async def get_categories(session: AsyncSession) -> list[Category]:
    stmt = select(Category).order_by(Category.name)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_category_by_id(session: AsyncSession, category_id: UUID) -> Category | None:
    stmt = select(Category).where(Category.id == category_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def create_category(session: AsyncSession, data: CategoryCreate) -> Category:
    category = Category(name=data.name, parent_id=data.parent_id)
    session.add(category)
    await session.flush()
    return category


async def get_products(
    session: AsyncSession,
    category_id: UUID | None = None,
    keyword: str | None = None,
    page: int = 1,
    size: int = 20,
) -> tuple[list[Product], int]:
    stmt = select(Product).where(Product.is_active == True)

    if category_id:
        stmt = stmt.where(Product.category_id == category_id)

    if keyword:
        pattern = f"%{keyword}%"
        stmt = stmt.where(
            or_(Product.name.ilike(pattern), Product.description.ilike(pattern))
        )

    count_stmt = select(func.count()).select_from(stmt.subquery())
    result = await session.execute(count_stmt)
    total = result.scalar() or 0

    stmt = stmt.offset((page - 1) * size).limit(size).order_by(Product.created_at.desc())
    result = await session.execute(stmt)
    return list(result.scalars().all()), total


async def get_product_by_id(session: AsyncSession, product_id: UUID) -> Product | None:
    stmt = select(Product).where(Product.id == product_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def create_product(session: AsyncSession, data: ProductCreate) -> Product:
    product = Product(
        name=data.name,
        description=data.description,
        category_id=data.category_id,
        price=data.price,
        stock=data.stock,
        images=data.images,
        tags=data.tags,
    )
    session.add(product)
    await session.flush()
    return product


async def update_product_stock(session: AsyncSession, product_id: UUID, delta: int) -> Product | None:
    product = await get_product_by_id(session, product_id)
    if not product:
        return None
    product.stock = max(0, product.stock + delta)
    await session.flush()
    return product


async def add_favorite(session: AsyncSession, user_id: UUID, product_id: UUID) -> Favorite:
    stmt = select(Favorite).where(
        Favorite.user_id == user_id,
        Favorite.product_id == product_id,
    )
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()
    if existing:
        return existing
    favorite = Favorite(user_id=user_id, product_id=product_id)
    session.add(favorite)
    await session.flush()
    return favorite


async def remove_favorite(session: AsyncSession, user_id: UUID, product_id: UUID) -> bool:
    stmt = select(Favorite).where(
        Favorite.user_id == user_id,
        Favorite.product_id == product_id,
    )
    result = await session.execute(stmt)
    favorite = result.scalar_one_or_none()
    if not favorite:
        return False
    await session.delete(favorite)
    return True


async def get_user_favorites(session: AsyncSession, user_id: UUID) -> list[Favorite]:
    stmt = (
        select(Favorite)
        .where(Favorite.user_id == user_id)
        .options(selectinload(Favorite.product))
        .order_by(Favorite.created_at.desc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())
