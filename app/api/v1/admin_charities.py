from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.charity import CharityReview, CharityResponse
from app.services.charity import CharityService


router = APIRouter(
    prefix="/admin/charities",
    tags=["Admin - Charity Verification"],
)


@router.get(
    "/",
    response_model=list[CharityResponse],
)
async def list_charity_applications(
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    service = CharityService(db)
    return await service.list_applications()


@router.patch(
    "/{charity_id}/review",
    response_model=CharityResponse,
)
async def review_charity_application(
    charity_id: int,
    data: CharityReview,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    service = CharityService(db)
    return await service.review_application(
        charity_id,
        data,
        admin,
    )