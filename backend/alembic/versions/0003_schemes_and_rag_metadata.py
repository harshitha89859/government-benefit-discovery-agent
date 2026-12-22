"""Create scheme_categories, schemes, scheme_documents, scheme_embeddings_metadata,
scheme_ingestion_jobs, and discovery_sessions tables for Module 3.

Revision ID: 0003_schemes_and_rag
Revises: 0002_citizen_profiles_family
Create Date: 2026-12-16 00:30:00+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003_schemes_and_rag"
down_revision: Union[str, None] = "0002_citizen_profiles_family"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "scheme_categories",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("category_name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("category_name", name="uq_scheme_categories_category_name"),
    )
    op.create_index(
        "ix_scheme_categories_category_name",
        "scheme_categories",
        ["category_name"],
        unique=True,
    )

    op.create_table(
        "schemes",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("scheme_code", sa.String(length=80), nullable=True),
        sa.Column("scheme_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("department", sa.String(length=200), nullable=False),
        sa.Column("scheme_level", sa.String(length=32), nullable=False),
        sa.Column("applicable_state", sa.String(length=100), nullable=True),
        sa.Column("category_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("category", sa.String(length=120), nullable=False),
        sa.Column("target_beneficiaries", sa.Text(), nullable=False),
        sa.Column("benefits", sa.Text(), nullable=False),
        sa.Column("eligibility_summary", sa.Text(), nullable=False),
        sa.Column("income_conditions", sa.Text(), nullable=True),
        sa.Column("age_conditions", sa.Text(), nullable=True),
        sa.Column("education_conditions", sa.Text(), nullable=True),
        sa.Column("occupation_conditions", sa.Text(), nullable=True),
        sa.Column("application_procedure", sa.Text(), nullable=False),
        sa.Column("official_url", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column(
            "verification_status",
            sa.String(length=40),
            nullable=False,
            server_default="verified",
        ),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["category_id"], ["scheme_categories.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("scheme_code", name="uq_schemes_scheme_code"),
    )
    op.create_index("ix_schemes_scheme_name", "schemes", ["scheme_name"], unique=False)
    op.create_index("ix_schemes_scheme_level", "schemes", ["scheme_level"], unique=False)
    op.create_index("ix_schemes_applicable_state", "schemes", ["applicable_state"], unique=False)
    op.create_index("ix_schemes_category_id", "schemes", ["category_id"], unique=False)
    op.create_index("ix_schemes_category", "schemes", ["category"], unique=False)
    op.create_index(
        "ix_schemes_verification_status",
        "schemes",
        ["verification_status"],
        unique=False,
    )
    op.create_index("ix_schemes_is_active", "schemes", ["is_active"], unique=False)
    op.create_index(
        "ix_schemes_level_state_category",
        "schemes",
        ["scheme_level", "applicable_state", "category"],
        unique=False,
    )

    op.create_table(
        "scheme_documents",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("scheme_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("document_name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_mandatory", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "document_type",
            sa.String(length=40),
            nullable=False,
            server_default="required_document",
        ),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("content_hash", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["scheme_id"], ["schemes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_scheme_documents_scheme_id", "scheme_documents", ["scheme_id"], unique=False)
    op.create_index(
        "ix_scheme_documents_content_hash",
        "scheme_documents",
        ["content_hash"],
        unique=False,
    )

    op.create_table(
        "scheme_embeddings_metadata",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("scheme_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("document_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("chroma_collection", sa.String(length=120), nullable=False),
        sa.Column("chroma_document_id", sa.String(length=160), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("document_title", sa.String(length=255), nullable=False),
        sa.Column(
            "verification_status",
            sa.String(length=40),
            nullable=False,
            server_default="verified",
        ),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["scheme_documents.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["scheme_id"], ["schemes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "chroma_document_id",
            name="uq_scheme_embeddings_metadata_chroma_document_id",
        ),
    )
    op.create_index(
        "ix_scheme_embeddings_metadata_scheme_id",
        "scheme_embeddings_metadata",
        ["scheme_id"],
        unique=False,
    )
    op.create_index(
        "ix_scheme_embeddings_metadata_document_id",
        "scheme_embeddings_metadata",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_scheme_embeddings_metadata_chroma_document_id",
        "scheme_embeddings_metadata",
        ["chroma_document_id"],
        unique=True,
    )
    op.create_index(
        "ix_scheme_embeddings_metadata_content_hash",
        "scheme_embeddings_metadata",
        ["content_hash"],
        unique=False,
    )

    op.create_table(
        "scheme_ingestion_jobs",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("triggered_by", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="pending"),
        sa.Column("sources_processed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("chunks_indexed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duplicates_skipped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("flagged_for_review", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["triggered_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "discovery_sessions",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("query_text", sa.Text(), nullable=True),
        sa.Column("selected_categories", sa.JSON(), nullable=True),
        sa.Column("selected_state", sa.String(length=100), nullable=True),
        sa.Column("intent_summary", sa.JSON(), nullable=True),
        sa.Column("recommendations", sa.JSON(), nullable=False),
        sa.Column("agent_trace", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="completed"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_discovery_sessions_user_id", "discovery_sessions", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_discovery_sessions_user_id", table_name="discovery_sessions")
    op.drop_table("discovery_sessions")
    op.drop_table("scheme_ingestion_jobs")
    op.drop_index(
        "ix_scheme_embeddings_metadata_content_hash",
        table_name="scheme_embeddings_metadata",
    )
    op.drop_index(
        "ix_scheme_embeddings_metadata_chroma_document_id",
        table_name="scheme_embeddings_metadata",
    )
    op.drop_index(
        "ix_scheme_embeddings_metadata_document_id",
        table_name="scheme_embeddings_metadata",
    )
    op.drop_index(
        "ix_scheme_embeddings_metadata_scheme_id",
        table_name="scheme_embeddings_metadata",
    )
    op.drop_table("scheme_embeddings_metadata")
    op.drop_index("ix_scheme_documents_content_hash", table_name="scheme_documents")
    op.drop_index("ix_scheme_documents_scheme_id", table_name="scheme_documents")
    op.drop_table("scheme_documents")
    op.drop_index("ix_schemes_level_state_category", table_name="schemes")
    op.drop_index("ix_schemes_is_active", table_name="schemes")
    op.drop_index("ix_schemes_verification_status", table_name="schemes")
    op.drop_index("ix_schemes_category", table_name="schemes")
    op.drop_index("ix_schemes_category_id", table_name="schemes")
    op.drop_index("ix_schemes_applicable_state", table_name="schemes")
    op.drop_index("ix_schemes_scheme_level", table_name="schemes")
    op.drop_index("ix_schemes_scheme_name", table_name="schemes")
    op.drop_table("schemes")
    op.drop_index("ix_scheme_categories_category_name", table_name="scheme_categories")
    op.drop_table("scheme_categories")
