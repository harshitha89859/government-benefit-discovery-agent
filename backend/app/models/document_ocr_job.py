import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.citizen_document import CitizenDocument
    from app.models.document_extracted_data import DocumentExtractedData
    from app.models.user import User


class DocumentOcrJob(Base):
    """Stores OCR execution metadata, raw extracted text, confidence, and processing history."""

    __tablename__ = "document_ocr_jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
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
    ocr_engine: Mapped[str] = mapped_column(String(50), nullable=False, default="tesseract")
    extraction_method: Mapped[str] = mapped_column(String(60), nullable=False, default="image_ocr")
    processing_status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="pending",
        index=True,
    )
    page_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    preprocessing_steps: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    low_confidence_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ocr_warnings: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        index=True,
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

    document: Mapped["CitizenDocument"] = relationship("CitizenDocument")
    user: Mapped["User"] = relationship("User")
    extracted_record: Mapped["DocumentExtractedData | None"] = relationship(
        "DocumentExtractedData",
        back_populates="ocr_job",
        uselist=False,
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_document_ocr_jobs_doc_processed", "document_id", "processed_at"),
        Index("ix_document_ocr_jobs_user_processed", "user_id", "processed_at"),
    )
