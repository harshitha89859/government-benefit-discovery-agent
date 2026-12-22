import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.citizen_application import CitizenApplication
    from app.models.citizen_document import CitizenDocument
    from app.models.scheme import Scheme
    from app.models.user import User


class ApplicationSubmission(Base):
    """Stores citizen-reported official portal submission records and private receipt references."""

    __tablename__ = "application_submissions"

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
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("schemes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    portal_name: Mapped[str] = mapped_column(String(200), nullable=False)
    portal_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    reference_number: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    submission_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    acknowledgement_file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("citizen_documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    submission_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    submission_recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    confirmation_source: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="CITIZEN_REPORTED",
    )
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

    application: Mapped["CitizenApplication"] = relationship("CitizenApplication")
    citizen: Mapped["User"] = relationship("User")
    scheme: Mapped["Scheme"] = relationship("Scheme")
    acknowledgement_file: Mapped["CitizenDocument | None"] = relationship("CitizenDocument")

    __table_args__ = (
        Index("ix_submissions_citizen_recorded", "citizen_id", "submission_recorded_at"),
    )
