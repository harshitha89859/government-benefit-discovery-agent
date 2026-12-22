import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.eligibility_assessment import EligibilityAssessment


class EligibilityAssessmentDetail(Base):
    """Per-criterion evaluation record inside a citizen's eligibility assessment."""

    __tablename__ = "eligibility_assessment_details"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("eligibility_assessments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    criterion_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scheme_eligibility_rules.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    criterion_name: Mapped[str] = mapped_column(String(200), nullable=False)
    criterion_category: Mapped[str] = mapped_column(String(80), nullable=False)
    profile_field: Mapped[str] = mapped_column(String(120), nullable=False)
    actual_value: Mapped[dict | list | str | int | float | bool | None] = mapped_column(
        JSON,
        nullable=True,
    )
    expected_value: Mapped[dict | list | str | int | float | bool | None] = mapped_column(
        JSON,
        nullable=True,
    )
    operator: Mapped[str] = mapped_column(String(40), nullable=False)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    evaluation_result: Mapped[str] = mapped_column(String(40), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    assessment: Mapped["EligibilityAssessment"] = relationship(
        "EligibilityAssessment",
        back_populates="details",
    )
