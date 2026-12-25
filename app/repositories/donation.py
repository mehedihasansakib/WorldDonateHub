from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.donation import Donation

class DonationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, donation: Donation) -> Donation:
        self.db.add(donation)
        await self.db.flush()
        return donation

    async def get_by_id(
        self,
        donation_id: int,
    ) -> Donation | None:
        return await self.db.get(Donation, donation_id)

    async def get_by_reference(
        self,
        reference: str,
    ) -> Donation | None:
        result = await self.db.execute(
            select(Donation).where(
                Donation.reference == reference
            )
        )

        return result.scalar_one_or_none()

    async def get_by_donor(
        self,
        donor_id: int,
    ) -> list[Donation]:
        result = await self.db.execute(
            select(Donation)
            .where(Donation.donor_id == donor_id)
            .order_by(Donation.created_at.desc())
        )

        return list(result.scalars().all())

    async def get_by_campaign(
        self,
        campaign_id: int,
    ) -> list[Donation]:
        result = await self.db.execute(
            select(Donation)
            .where(Donation.campaign_id == campaign_id)
            .order_by(Donation.created_at.desc())
        )

        return list(result.scalars().all())