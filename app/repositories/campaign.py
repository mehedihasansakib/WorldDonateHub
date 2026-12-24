from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign import Campaign, CampaignStatus


class CampaignRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, campaign: Campaign) -> Campaign:
        self.db.add(campaign)
        await self.db.flush()
        return campaign

    async def get_by_id(self, campaign_id: int) -> Campaign | None:
        return await self.db.get(Campaign, campaign_id)

    async def get_by_charity(
        self,
        charity_id: int,
    ) -> list[Campaign]:
        result = await self.db.execute(
            select(Campaign)
            .where(Campaign.charity_id == charity_id)
            .order_by(Campaign.created_at.desc())
        )

        return list(result.scalars().all())

    async def get_public_campaigns(self) -> list[Campaign]:
        result = await self.db.execute(
            select(Campaign)
            .where(Campaign.status == CampaignStatus.ACTIVE)
            .order_by(Campaign.created_at.desc())
        )

        return list(result.scalars().all())

    async def get_all(self) -> list[Campaign]:
        result = await self.db.execute(
            select(Campaign)
            .order_by(Campaign.created_at.desc())
        )

        return list(result.scalars().all())