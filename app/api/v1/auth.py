from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.user import (
    UserCreate,
    UserResponse,
    UserLogin,
    AuthTokenResponse,
    RefreshTokenRequest,
)

from app.services.user import UserService
from app.services.auth import AuthService

from app.api.deps import get_current_user
from app.models.user import User


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    service = UserService(db)

    return await service.register(data)


@router.post(
    "/login",
    response_model=AuthTokenResponse,
)
async def login(
    data: UserLogin,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)

    return await service.login(data)


@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
)
async def refresh_token(
    data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)

    return await service.refresh(data.refresh_token)


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
)
async def logout(
    data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)

    await service.logout(data.refresh_token)

    return {
        "message": "Successfully logged out",
    }


@router.get(
    "/me",
    response_model=UserResponse,
)
async def get_me(
    current_user: User = Depends(get_current_user),
):
    return current_user