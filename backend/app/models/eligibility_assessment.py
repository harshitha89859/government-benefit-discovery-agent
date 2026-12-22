import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.eligibility_assessment_detail import EligibilityAssessmentDetail
    from app.models.scheme import Scheme


class EligibilityAssessment(Base):
    """Stores preliminary eligibility evaluation history for an authenticated citizen."""

    __tablename__ = "eligibility_assessments"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("schemes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    overall_result: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    rule_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    summary: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    scheme: Mapped["Scheme"] = relationship("Scheme")
    details: Mapped[list["EligibilityAssessmentDetail"]] = relationship(
        "EligibilityAssessmentDetail",
        back_populates="assessment",
        cascade="all, delete-orphan",
        order_by="EligibilityAssessmentDetail.created_at",
    )

    __table_args__ = (
        Index("ix_eligibility_assessments_user_evaluated", "user_id", "evaluated_at"),
    )
