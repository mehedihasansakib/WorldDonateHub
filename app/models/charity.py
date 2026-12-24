import enum
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CharityStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Charity(Base):
    __tablename__ = "charities"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    owner_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )

    organization_name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    registration_number: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )

    description: Mapped[str] = mapped_column(Text, nullable=False)

    contact_email: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    contact_phone: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    address: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    website: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    status: Mapped[CharityStatus] = mapped_column(
        Enum(CharityStatus, name="charity_status"),
        default=CharityStatus.PENDING,
        nullable=False,
    )

    rejection_reason: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    reviewed_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )