import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.scheme_application_form import SchemeApplicationForm


class SchemeApplicationFormField(Base):
    """Defines an individual scheme application form field, validation rules, and auto-fill mappings."""

    __tablename__ = "scheme_application_form_fields"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    form_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scheme_application_forms.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_key: Mapped[str] = mapped_column(String(80), nullable=False)
    field_key: Mapped[str] = mapped_column(String(100), nullable=False)
    field_label: Mapped[str] = mapped_column(String(200), nullable=False)
    field_type: Mapped[str] = mapped_column(String(40), nullable=False, default="text")
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    options: Mapped[list[Any] | None] = mapped_column(JSON, nullable=True)
    profile_mapping_key: Mapped[str | None] = mapped_column(String(120), nullable=True)
    ocr_mapping_key: Mapped[str | None] = mapped_column(String(120), nullable=True)
    ocr_document_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    validation_rules: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    form: Mapped["SchemeApplicationForm"] = relationship(
        "SchemeApplicationForm",
        back_populates="fields",
    )

    __table_args__ = (
        UniqueConstraint("form_id", "field_key", name="uq_form_field_key"),
        Index("ix_form_fields_form_order", "form_id", "display_order"),
    )
