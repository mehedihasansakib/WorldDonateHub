from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException
from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.campaign import (
    CampaignCreate,
    CampaignResponse,
    CampaignUpdate,
    CampaignStatus
)
from app.services.campaign import CampaignService


router = APIRouter(
    prefix="/campaigns",
    tags=["Campaigns"],
)


@router.post(
    "/",
    response_model=CampaignResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_campaign(
    data: CampaignCreate,
    current_user: User = Depends(
        require_roles(UserRole.CHARITY)
    ),
    db: AsyncSession = Depends(get_db),
):
    service = CampaignService(db)

    return await service.create_campaign(
        data,
        current_user,
    )


@router.get(
    "/my-campaigns",
    response_model=list[CampaignResponse],
)
async def get_my_campaigns(
    current_user: User = Depends(
        require_roles(UserRole.CHARITY)
    ),
    db: AsyncSession = Depends(get_db),
):
    service = CampaignService(db)

    return await service.get_my_campaigns(current_user)


@router.patch(
    "/{campaign_id}",
    response_model=CampaignResponse,
)
async def update_campaign(
    campaign_id: int,
    data: CampaignUpdate,
    current_user: User = Depends(
        require_roles(UserRole.CHARITY)
    ),
    db: AsyncSession = Depends(get_db),
):
    service = CampaignService(db)

    return await service.update_campaign(
        campaign_id,
        data,
        current_user,
    )


@router.get(
    "/",
    response_model=list[CampaignResponse],
)
async def get_public_campaigns(
    db: AsyncSession = Depends(get_db),
):
    service = CampaignService(db)

    return await service.list_public_campaigns()


@router.get(
    "/{campaign_id}",
    response_model=CampaignResponse,
)
async def get_public_campaign(
    campaign_id: int,
    db: AsyncSession = Depends(get_db),
):
    service = CampaignService(db)

    campaign = await service.repository.get_by_id(
        campaign_id
    )

    from fastapi import HTTPException

    if campaign is None or campaign.status != CampaignStatus.ACTIVE:
        raise HTTPException(
            status_code=404,
            detail="Campaign not found",
        )

    return campaign