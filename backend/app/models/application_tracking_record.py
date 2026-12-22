import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.citizen_application import CitizenApplication
    from app.models.user import User


class ApplicationTrackingRecord(Base):
    """Stores portal tracking state, reference numbers, sync metadata, and verification source."""

    __tablename__ = "application_tracking_records"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("citizen_applications.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    citizen_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tracking_reference: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
        index=True,
    )
    submission_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    tracking_source: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="CITIZEN_REPORTED",
    )
    verification_status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="CITIZEN_REPORTED",
    )
    current_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="SUBMITTED",
        index=True,
    )
    status_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    additional_info_request: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_successful_sync_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_sync_error: Mapped[str | None] = mapped_column(Text, nullable=True)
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

    application: Mapped["CitizenApplication"] = relationship("CitizenApplication")
    citizen: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("ix_tracking_citizen_status", "citizen_id", "current_status"),
        Index("ix_tracking_citizen_updated", "citizen_id", "updated_at"),
    )
