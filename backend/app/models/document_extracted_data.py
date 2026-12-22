import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.citizen_document import CitizenDocument
    from app.models.document_ocr_job import DocumentOcrJob
    from app.models.user import User


class DocumentExtractedData(Base):
    """
    Stores structured OCR data separately from citizen-edited and citizen-confirmed values
    so Module 7 auto-fill uses only explicitly confirmed citizen records.
    """

    __tablename__ = "document_extracted_data"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    ocr_job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("document_ocr_jobs.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("citizen_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    document_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    raw_extracted_fields: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    citizen_edited_fields: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    confirmed_fields: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    field_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    validation_summary: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    review_status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="pending_review",
        index=True,
    )
    is_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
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
    )

    ocr_job: Mapped["DocumentOcrJob"] = relationship(
        "DocumentOcrJob",
        back_populates="extracted_record",
    )
    document: Mapped["CitizenDocument"] = relationship("CitizenDocument")
    user: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("ix_document_extracted_user_confirmed", "user_id", "is_confirmed"),
        Index("ix_document_extracted_user_type", "user_id", "document_type"),
    )
