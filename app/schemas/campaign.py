from datetime import date, datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from app.models.campaign import CampaignStatus


class CampaignCreate(BaseModel):
    title: str = Field(min_length=5, max_length=200)

    category: str = Field(
        min_length=3,
        max_length=100,
    )

    short_description: str = Field(
        min_length=10,
        max_length=300,
    )

    description: str = Field(min_length=30)

    goal_amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )

    currency: str = Field(
        default="USD",
        min_length=3,
        max_length=3,
    )

    start_date: date
    end_date: date

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper()

    @field_validator("end_date")
    @classmethod
    def validate_dates(cls, value: date, info):
        start_date = info.data.get("start_date")

        if start_date and value <= start_date:
            raise ValueError("End date must be after start date")

        return value


class CampaignUpdate(BaseModel):
    title: str | None = Field(
        default=None, min_length=5, max_length=200
    )

    category: str | None = Field(
        default=None, min_length=3, max_length=100
    )

    short_description: str | None = Field(
        default=None, min_length=10, max_length=300
    )

    description: str | None = Field(
        default=None, min_length=30
    )

    goal_amount: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=12,
        decimal_places=2,
    )

    start_date: date | None = None
    end_date: date | None = None

    model_config = ConfigDict(extra="forbid")


class CampaignResponse(BaseModel):
    id: int
    charity_id: int
    title: str
    category: str
    short_description: str
    description: str
    goal_amount: Decimal
    raised_amount: Decimal
    currency: str
    start_date: date
    end_date: date
    status: CampaignStatus
    rejection_reason: str | None
    reviewed_by: int | None
    reviewed_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CampaignReview(BaseModel):
    status: CampaignStatus
    rejection_reason: str | None = Field(
        default=None,
        max_length=2000,
    )