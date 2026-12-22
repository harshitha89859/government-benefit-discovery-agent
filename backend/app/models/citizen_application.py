import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.scheme import Scheme
    from app.models.scheme_application_form import SchemeApplicationForm
    from app.models.user import User


class CitizenApplication(Base):
    """Stores auto-filled and citizen-edited application drafts and confirmed readiness state."""

    __tablename__ = "citizen_applications"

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
    form_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scheme_application_forms.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="DRAFT",
        index=True,
    )
    field_values: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    field_sources: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    validation_summary: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    completion_percentage: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    citizen_acknowledged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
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
        index=True,
    )

    user: Mapped["User"] = relationship("User")
    scheme: Mapped["Scheme"] = relationship("Scheme")
    form: Mapped["SchemeApplicationForm"] = relationship("SchemeApplicationForm")

    __table_args__ = (
        Index("ix_citizen_applications_user_scheme", "user_id", "scheme_id"),
        Index("ix_citizen_applications_user_updated", "user_id", "updated_at"),
    )
