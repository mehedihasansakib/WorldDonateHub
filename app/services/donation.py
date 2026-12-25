from datetime import date
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign import Campaign, CampaignStatus
from app.models.donation import Donation, DonationStatus
from app.models.user import User
from app.repositories.donation import DonationRepository
from app.schemas.donation import DonationCreate

class DonationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = DonationRepository(db)

    async def create_donation(
        self,
        data: DonationCreate,
        current_user: User,
    ) -> Donation:

        campaign = await self.db.get(
            Campaign,
            data.campaign_id,
        )

        if campaign is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaign not found",
            )

        if campaign.status != CampaignStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This campaign is not accepting donations",
            )

        today = date.today()

        if today < campaign.start_date or today > campaign.end_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This campaign is outside its donation period",
            )

        amount = data.amount.quantize(Decimal("0.01"))

        if amount <= Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Donation amount must be greater than zero",
            )

        donation = Donation(
            donor_id=current_user.id,
            campaign_id=campaign.id,
            amount=amount,
            currency=campaign.currency,
            status=DonationStatus.PENDING,
        )

        try:
            await self.repository.create(donation)
            await self.db.commit()
            await self.db.refresh(donation)

            return donation

        except Exception:
            await self.db.rollback()
            raise

    async def get_my_donations(
        self,
        current_user: User,
    ) -> list[Donation]:

        return await self.repository.get_by_donor(
            current_user.id
        )

    async def get_donation_details(
        self,
        donation_id: int,
        current_user: User,
    ) -> Donation:

        donation = await self.repository.get_by_id(
            donation_id
        )

        if donation is None or donation.donor_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Donation not found",
            )

        return donation