from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from apps.users.models import User
from apps.users.schemas import UserCreate, UserLogin, UserResponse, TokenResponse
from apps.users import service as user_service
from core.database import get_db
from core.errors import UnauthorizedError
from core.security import verify_token

auth_router = APIRouter(prefix="/auth", tags=["auth"])
users_router = APIRouter(prefix="/users", tags=["users"])


async def get_current_user(
    authorization: str = Header(...),
    session: AsyncSession = Depends(get_db),
) -> User:
    if not authorization.startswith("Bearer "):
        raise UnauthorizedError("无效的认证格式")
    token = authorization[7:]
    payload = verify_token(token)
    if not payload:
        raise UnauthorizedError("无效或已过期的令牌")
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError("无效的令牌")
    try:
        user = await user_service.get_user_by_id(session, UUID(user_id))
    except ValueError:
        raise UnauthorizedError("无效的令牌")
    if not user:
        raise UnauthorizedError("用户不存在")
    return user


async def get_optional_user(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> User | None:
    authorization = request.headers.get("authorization") or request.headers.get("Authorization")
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization[7:]
    payload = verify_token(token)
    if not payload:
        return None
    user_id = payload.get("sub")
    if not user_id:
        return None
    try:
        return await user_service.get_user_by_id(session, UUID(user_id))
    except (ValueError, Exception):
        return None


@auth_router.post("/register", response_model=TokenResponse, status_code=201)
async def register(data: UserCreate, session: AsyncSession = Depends(get_db)):
    user, token = await user_service.register_user(session, data)
    return TokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
    )


@auth_router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin, session: AsyncSession = Depends(get_db)):
    user, token = await user_service.authenticate_user(session, data.email, data.password)
    return TokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
    )


@users_router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)
