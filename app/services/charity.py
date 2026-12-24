from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.charity import Charity, CharityStatus
from app.models.user import User, UserRole
from app.repositories.charity import CharityRepository
from app.schemas.charity import CharityCreate, CharityReview
from app.schemas.charity import CharityCreate, CharityReview, CharityUpdate

class CharityService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = CharityRepository(db)

    async def apply(
        self,
        data: CharityCreate,
        current_user: User,
    ) -> Charity:
        existing = await self.repository.get_by_owner(current_user.id)

        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already submitted a charity application",
            )

        existing_registration = (
            await self.repository.get_by_registration_number(
                data.registration_number
            )
        )

        if existing_registration:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This registration number is already registered",
            )

        charity = Charity(
            owner_user_id=current_user.id,
            organization_name=data.organization_name,
            registration_number=data.registration_number,
            description=data.description,
            contact_email=str(data.contact_email).lower(),
            contact_phone=data.contact_phone,
            address=data.address,
            website=str(data.website) if data.website else None,
            status=CharityStatus.PENDING,
        )

        try:
            await self.repository.create(charity)
            await self.db.commit()
            await self.db.refresh(charity)
            return charity
        except IntegrityError as exc:
            await self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The charity application conflicts with an existing record",
            ) from exc

    async def get_my_application(self, current_user: User) -> Charity:
        charity = await self.repository.get_by_owner(current_user.id)

        if charity is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No charity application found",
            )

        return charity

    async def list_applications(self) -> list[Charity]:
        return await self.repository.get_all()

    async def review_application(
        self,
        charity_id: int,
        data: CharityReview,
        admin: User,
    ) -> Charity:
        if data.status not in {
            CharityStatus.APPROVED,
            CharityStatus.REJECTED,
        }:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An application can only be approved or rejected",
            )

        if data.status == CharityStatus.REJECTED and not (
            data.rejection_reason and data.rejection_reason.strip()
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A rejection reason is required",
            )

        charity = await self.repository.get_by_id(charity_id)

        if charity is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Charity application not found",
            )

        if charity.status != CharityStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This application has already been reviewed",
            )

        owner = await self.db.get(User, charity.owner_user_id)

        if owner is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Charity owner not found",
            )

        charity.status = data.status
        charity.rejection_reason = (
            data.rejection_reason.strip()
            if data.status == CharityStatus.REJECTED
            and data.rejection_reason
            else None
        )
        charity.reviewed_by = admin.id
        charity.reviewed_at = datetime.now(timezone.utc)

        if data.status == CharityStatus.APPROVED:
            owner.role = UserRole.CHARITY

        try:
            await self.db.commit()
            await self.db.refresh(charity)
            return charity
        except Exception:
            await self.db.rollback()
            raise
        
async def get_profile(self, current_user: User) -> Charity:
    charity = await self.repository.get_by_owner(current_user.id)

    if charity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Charity profile not found",
        )

    if charity.status != CharityStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your charity application has not been approved",
        )

    return charity


async def update_profile(
    self,
    data: CharityUpdate,
    current_user: User,
) -> Charity:
    charity = await self.get_profile(current_user)

    update_data = data.model_dump(
        exclude_unset=True,
        mode="json",
    )

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided",
        )

    for field, value in update_data.items():
        setattr(charity, field, value)

    try:
        await self.repository.update(charity)
        await self.db.commit()
        await self.db.refresh(charity)
        return charity

    except Exception:
        await self.db.rollback()
        raise