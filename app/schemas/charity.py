from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl

from app.models.charity import CharityStatus


class CharityCreate(BaseModel):
    organization_name: str = Field(min_length=2, max_length=150)
    registration_number: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=20)
    contact_email: EmailStr
    contact_phone: str = Field(min_length=7, max_length=30)
    address: str = Field(min_length=5, max_length=255)
    website: HttpUrl | None = None


class CharityResponse(BaseModel):
    id: int
    owner_user_id: int
    organization_name: str
    registration_number: str
    description: str
    contact_email: EmailStr
    contact_phone: str
    address: str
    website: str | None
    status: CharityStatus
    rejection_reason: str | None
    reviewed_by: int | None
    reviewed_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CharityReview(BaseModel):
    status: CharityStatus
    rejection_reason: str | None = Field(default=None, max_length=2000)
    
class CharityUpdate(BaseModel):
    organization_name: str | None = Field(
        default=None, min_length=2, max_length=150
    )
    description: str | None = Field(
        default=None, min_length=20
    )
    contact_email: EmailStr | None = None
    contact_phone: str | None = Field(
        default=None, min_length=7, max_length=30
    )
    address: str | None = Field(
        default=None, min_length=5, max_length=255
    )
    website: HttpUrl | None = None

    model_config = ConfigDict(extra="forbid")