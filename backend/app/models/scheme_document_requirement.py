import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, JSON, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.scheme import Scheme


class SchemeDocumentRequirement(Base):
    """Verified document requirement specification for a government scheme."""

    __tablename__ = "scheme_document_requirements"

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
    document_type: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
        default="other",
        index=True,
    )
    document_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    accepted_formats: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
        default=lambda: ["pdf", "jpg", "jpeg", "png"],
    )
    maximum_file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=5 * 1024 * 1024,
    )
    validity_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    official_source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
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
        Index("ix_scheme_doc_req_scheme_mandatory", "scheme_id", "is_mandatory"),
    )
