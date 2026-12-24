from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.charity import CharityCreate, CharityResponse
from app.services.charity import CharityService
from app.schemas.charity import CharityUpdate
from app.models.user import UserRole
from app.api.deps import require_roles

router = APIRouter(
    prefix="/charities",
    tags=["Charities"],
)


@router.post(
    "/apply",
    response_model=CharityResponse,
    status_code=status.HTTP_201_CREATED,
)
async def apply_for_charity(
    data: CharityCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = CharityService(db)
    return await service.apply(data, current_user)


@router.get(
    "/my-application",
    response_model=CharityResponse,
)
async def get_my_application(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = CharityService(db)
    return await service.get_my_application(current_user)

@router.get(
    "/my-profile",
    response_model=CharityResponse,
)
async def get_charity_profile(
    current_user: User = Depends(require_roles(UserRole.CHARITY)),
    db: AsyncSession = Depends(get_db),
):
    service = CharityService(db)
    return await service.get_profile(current_user)


@router.patch(
    "/my-profile",
    response_model=CharityResponse,
)
async def update_charity_profile(
    data: CharityUpdate,
    current_user: User = Depends(require_roles(UserRole.CHARITY)),
    db: AsyncSession = Depends(get_db),
):
    service = CharityService(db)
    return await service.update_profile(data, current_user)