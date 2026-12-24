from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign import Campaign, CampaignStatus
from app.models.charity import Charity, CharityStatus
from app.models.user import User
from app.repositories.campaign import CampaignRepository
from app.schemas.campaign import (
    CampaignCreate,
    CampaignReview,
    CampaignUpdate,
)


class CampaignService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = CampaignRepository(db)

    async def get_approved_charity(
        self,
        user_id: int,
    ) -> Charity:
        result = await self.db.execute(
            select(Charity).where(
                Charity.owner_user_id == user_id,
                Charity.status == CharityStatus.APPROVED,
            )
        )

        charity = result.scalar_one_or_none()

        if charity is None:
            raise HTTPException(
                status_code=403,
                detail="Only approved charities can manage campaigns",
            )

        return charity

    async def create_campaign(
        self,
        data: CampaignCreate,
        current_user: User,
    ) -> Campaign:

        charity = await self.get_approved_charity(
            current_user.id
        )

        if data.start_date < datetime.now().date():
            raise HTTPException(
                status_code=400,
                detail="Campaign start date cannot be in the past",
            )

        campaign = Campaign(
            charity_id=charity.id,
            title=data.title,
            category=data.category,
            short_description=data.short_description,
            description=data.description,
            goal_amount=data.goal_amount,
            currency=data.currency,
            start_date=data.start_date,
            end_date=data.end_date,
            status=CampaignStatus.PENDING_REVIEW,
        )

        try:
            await self.repository.create(campaign)
            await self.db.commit()
            await self.db.refresh(campaign)
            return campaign

        except Exception:
            await self.db.rollback()
            raise

    async def get_my_campaigns(
        self,
        current_user: User,
    ) -> list[Campaign]:

        charity = await self.get_approved_charity(
            current_user.id
        )

        return await self.repository.get_by_charity(
            charity.id
        )

    async def update_campaign(
        self,
        campaign_id: int,
        data: CampaignUpdate,
        current_user: User,
    ) -> Campaign:

        charity = await self.get_approved_charity(
            current_user.id
        )

        campaign = await self.repository.get_by_id(
            campaign_id
        )

        if campaign is None or campaign.charity_id != charity.id:
            raise HTTPException(
                status_code=404,
                detail="Campaign not found",
            )

        if campaign.status not in {
            CampaignStatus.PENDING_REVIEW,
            CampaignStatus.REJECTED,
        }:
            raise HTTPException(
                status_code=409,
                detail="Only pending or rejected campaigns can be edited",
            )

        update_data = data.model_dump(exclude_unset=True)

        if not update_data:
            raise HTTPException(
                status_code=400,
                detail="No update data provided",
            )

        start_date = update_data.get(
            "start_date", campaign.start_date
        )
        end_date = update_data.get(
            "end_date", campaign.end_date
        )

        if end_date <= start_date:
            raise HTTPException(
                status_code=400,
                detail="End date must be after start date",
            )

        if start_date < datetime.now().date():
            raise HTTPException(
                status_code=400,
                detail="Campaign start date cannot be in the past",
            )

        for field, value in update_data.items():
            setattr(campaign, field, value)

        # A rejected campaign must be reviewed again after editing.
        campaign.status = CampaignStatus.PENDING_REVIEW
        campaign.rejection_reason = None

        try:
            await self.db.commit()
            await self.db.refresh(campaign)
            return campaign

        except Exception:
            await self.db.rollback()
            raise

    async def list_public_campaigns(self) -> list[Campaign]:
        return await self.repository.get_public_campaigns()

    async def list_all_campaigns(self) -> list[Campaign]:
        return await self.repository.get_all()

    async def review_campaign(
        self,
        campaign_id: int,
        data: CampaignReview,
        admin: User,
    ) -> Campaign:

        if data.status not in {
            CampaignStatus.ACTIVE,
            CampaignStatus.REJECTED,
        }:
            raise HTTPException(
                status_code=400,
                detail="Campaign can only be approved or rejected",
            )

        if (
            data.status == CampaignStatus.REJECTED
            and not (
                data.rejection_reason
                and data.rejection_reason.strip()
            )
        ):
            raise HTTPException(
                status_code=400,
                detail="A rejection reason is required",
            )

        campaign = await self.repository.get_by_id(
            campaign_id
        )

        if campaign is None:
            raise HTTPException(
                status_code=404,
                detail="Campaign not found",
            )

        if campaign.status != CampaignStatus.PENDING_REVIEW:
            raise HTTPException(
                status_code=409,
                detail="This campaign has already been reviewed",
            )

        if data.status == CampaignStatus.ACTIVE:
            if campaign.end_date <= datetime.now().date():
                raise HTTPException(
                    status_code=400,
                    detail="Cannot approve an expired campaign",
                )

        campaign.status = data.status
        campaign.rejection_reason = (
            data.rejection_reason.strip()
            if data.status == CampaignStatus.REJECTED
            and data.rejection_reason
            else None
        )
        campaign.reviewed_by = admin.id
        campaign.reviewed_at = datetime.now(timezone.utc)

        try:
            await self.db.commit()
            await self.db.refresh(campaign)
            return campaign

        except Exception:
            await self.db.rollback()
            raise