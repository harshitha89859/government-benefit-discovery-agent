import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.scheme import Scheme
    from app.models.scheme_application_form_field import SchemeApplicationFormField


class SchemeApplicationForm(Base):
    """Stores scheme-specific application form definitions and section structures."""

    __tablename__ = "scheme_application_forms"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("schemes.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    form_name: Mapped[str] = mapped_column(String(200), nullable=False)
    form_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sections: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    form_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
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
    fields: Mapped[list["SchemeApplicationFormField"]] = relationship(
        "SchemeApplicationFormField",
        back_populates="form",
        cascade="all, delete-orphan",
        order_by="SchemeApplicationFormField.display_order.asc()",
    )
