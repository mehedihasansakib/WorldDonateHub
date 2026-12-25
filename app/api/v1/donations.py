from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.donation import (
    DonationCreate,
    DonationResponse,
)
from app.services.donation import DonationService

router = APIRouter(
    prefix="/donations",
    tags=["Donations"],
)

@router.post(
    "/",
    response_model=DonationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_donation(
    data: DonationCreate,
    current_user: User = Depends(
        require_roles(UserRole.DONOR)
    ),
    db: AsyncSession = Depends(get_db),
):
    service = DonationService(db)

    return await service.create_donation(
        data,
        current_user,
    )

@router.get(
    "/my-donations",
    response_model=list[DonationResponse],
)
async def get_my_donations(
    current_user: User = Depends(
        require_roles(UserRole.DONOR)
    ),
    db: AsyncSession = Depends(get_db),
):
    service = DonationService(db)

    return await service.get_my_donations(current_user)

@router.get(
    "/{donation_id}",
    response_model=DonationResponse,
)
async def get_donation_details(
    donation_id: int,
    current_user: User = Depends(
        require_roles(UserRole.DONOR)
    ),
    db: AsyncSession = Depends(get_db),
):
    service = DonationService(db)

    return await service.get_donation_details(
        donation_id,
        current_user,
    )