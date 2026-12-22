import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.scheme import Scheme


class SchemeEligibilityRule(Base):
    """Structured, source-verified eligibility criterion for a government scheme."""

    __tablename__ = "scheme_eligibility_rules"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("schemes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    criterion_name: Mapped[str] = mapped_column(String(200), nullable=False)
    criterion_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    criterion_category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    profile_field: Mapped[str] = mapped_column(String(120), nullable=False)
    operator: Mapped[str] = mapped_column(String(40), nullable=False)
    expected_value: Mapped[dict | list | str | int | float | bool | None] = mapped_column(
        JSON,
        nullable=True,
    )
    is_mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    condition_group: Mapped[str] = mapped_column(String(64), nullable=False, default="default")
    logical_operator: Mapped[str] = mapped_column(String(8), nullable=False, default="AND")
    official_source_url: Mapped[str] = mapped_column(Text, nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="verified",
        index=True,
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    rule_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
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

    scheme: Mapped["Scheme"] = relationship("Scheme")

    __table_args__ = (
        Index("ix_eligibility_rules_scheme_group", "scheme_id", "condition_group"),
    )
