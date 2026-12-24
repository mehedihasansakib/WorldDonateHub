from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.campaign import (
    CampaignReview,
    CampaignResponse,
)
from app.services.campaign import CampaignService


router = APIRouter(
    prefix="/admin/campaigns",
    tags=["Admin - Campaign Management"],
)


@router.get(
    "/",
    response_model=list[CampaignResponse],
)
async def list_all_campaigns(
    admin: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
    db: AsyncSession = Depends(get_db),
):
    service = CampaignService(db)

    return await service.list_all_campaigns()


@router.patch(
    "/{campaign_id}/review",
    response_model=CampaignResponse,
)
async def review_campaign(
    campaign_id: int,
    data: CampaignReview,
    admin: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
    db: AsyncSession = Depends(get_db),
):
    service = CampaignService(db)

    return await service.review_campaign(
        campaign_id,
        data,
        admin,
    )