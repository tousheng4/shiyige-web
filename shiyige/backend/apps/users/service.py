from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.users.models import User
from apps.users.schemas import UserCreate
from core.errors import DuplicateError, UnauthorizedError
from core.security import hash_password, verify_password, create_access_token


async def register_user(session: AsyncSession, data: UserCreate) -> tuple[User, str]:
    stmt = select(User).where(User.email == data.email)
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()
    if existing:
        raise DuplicateError("该邮箱已被注册")

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        nickname=data.nickname,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)

    token = create_access_token({"sub": str(user.id)})
    return user, token


async def authenticate_user(session: AsyncSession, email: str, password: str) -> tuple[User, str]:
    stmt = select(User).where(User.email == email)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.password_hash):
        raise UnauthorizedError("邮箱或密码错误")

    token = create_access_token({"sub": str(user.id)})
    return user, token


async def get_user_by_id(session: AsyncSession, user_id: UUID) -> User | None:
    stmt = select(User).where(User.id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()
