from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.services.payment import PaymentService


router = APIRouter(
    prefix="/payments",
    tags=["Payments"],
)


@router.post("/donations/{donation_id}/checkout")
async def create_donation_checkout(
    donation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_roles(UserRole.DONOR)
    ),
):
    service = PaymentService(db)

    return await service.create_checkout_session(
        donation_id=donation_id,
        current_user=current_user,
    )