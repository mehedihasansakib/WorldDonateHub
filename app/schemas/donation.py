from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.donation import DonationStatus

class DonationCreate(BaseModel):
    campaign_id: int = Field(gt=0)

    amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )

class DonationResponse(BaseModel):
    id: int
    reference: str
    donor_id: int
    campaign_id: int
    amount: Decimal
    currency: str
    status: DonationStatus
    payment_provider: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)