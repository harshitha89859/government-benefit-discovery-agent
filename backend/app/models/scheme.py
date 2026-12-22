import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import utc_now

if TYPE_CHECKING:
    from app.models.scheme_category import SchemeCategory
    from app.models.scheme_document import SchemeDocument


class Scheme(Base):
    """Verified central and state government welfare scheme catalog record."""

    __tablename__ = "schemes"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    scheme_code: Mapped[str | None] = mapped_column(String(80), unique=True, nullable=True)
    scheme_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    department: Mapped[str] = mapped_column(String(200), nullable=False)
    scheme_level: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    applicable_state: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scheme_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    category: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    target_beneficiaries: Mapped[str] = mapped_column(Text, nullable=False)
    benefits: Mapped[str] = mapped_column(Text, nullable=False)
    eligibility_summary: Mapped[str] = mapped_column(Text, nullable=False)
    income_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    age_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    education_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    occupation_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    application_procedure: Mapped[str] = mapped_column(Text, nullable=False)
    official_url: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="verified",
        index=True,
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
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

    category_ref: Mapped["SchemeCategory | None"] = relationship(
        "SchemeCategory",
        back_populates="schemes",
    )
    documents: Mapped[list["SchemeDocument"]] = relationship(
        "SchemeDocument",
        back_populates="scheme",
        cascade="all, delete-orphan",
    )
    embeddings_metadata: Mapped[list["SchemeEmbeddingMetadata"]] = relationship(
        "SchemeEmbeddingMetadata",
        back_populates="scheme",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_schemes_level_state_category", "scheme_level", "applicable_state", "category"),
    )


class SchemeEmbeddingMetadata(Base):
    """Links ChromaDB vector records to relational scheme and official source records."""

    __tablename__ = "scheme_embeddings_metadata"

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
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scheme_documents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    chroma_collection: Mapped[str] = mapped_column(String(120), nullable=False)
    chroma_document_id: Mapped[str] = mapped_column(
        String(160),
        unique=True,
        nullable=False,
        index=True,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    document_title: Mapped[str] = mapped_column(String(255), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(40), nullable=False, default="verified")
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    scheme: Mapped["Scheme"] = relationship("Scheme", back_populates="embeddings_metadata")


class DiscoverySession(Base):
    """Persists LangGraph scheme discovery sessions strictly scoped to the citizen."""

    __tablename__ = "discovery_sessions"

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
    query_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    selected_categories: Mapped[list | None] = mapped_column(JSON, nullable=True)
    selected_state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    intent_summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    recommendations: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    agent_trace: Mapped[list | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="completed")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
