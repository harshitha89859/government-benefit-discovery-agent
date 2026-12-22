import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.family_detail import FamilyDetail
    from app.models.user import User


class CitizenProfile(Base):
    """
    Comprehensive citizen profile for scheme discovery, eligibility analysis,
    document verification, and application auto-fill (Modules 2-7).
    """

    __tablename__ = "citizen_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )

    # Personal Information (name, email, mobile_number live in users table)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    gender: Mapped[str | None] = mapped_column(String(32), nullable=True)
    marital_status: Mapped[str | None] = mapped_column(String(32), nullable=True)

    # Location Information
    state: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    mandal: Mapped[str | None] = mapped_column(String(100), nullable=True)
    village_or_city: Mapped[str | None] = mapped_column(String(120), nullable=True)
    pincode: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    residential_address: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Education Information
    highest_qualification: Mapped[str | None] = mapped_column(String(64), nullable=True)
    current_education_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    course_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    institution_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    completion_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currently_studying: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    # Occupation Information
    occupation_category: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    occupation: Mapped[str | None] = mapped_column(String(120), nullable=True)
    employment_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    organization_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    monthly_income: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)

    # Income Information (INR)
    annual_personal_income: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    annual_family_income: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    income_source: Mapped[str | None] = mapped_column(String(64), nullable=True)
    income_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    income_disclosure_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="disclosed",
    )

    profile_completion: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    user: Mapped["User"] = relationship("User", back_populates="citizen_profile")
    family_members: Mapped[list["FamilyDetail"]] = relationship(
        "FamilyDetail",
        back_populates="profile",
        cascade="all, delete-orphan",
        order_by="FamilyDetail.created_at",
    )

    __table_args__ = (
        Index("ix_citizen_profiles_state_district", "state", "district"),
    )
