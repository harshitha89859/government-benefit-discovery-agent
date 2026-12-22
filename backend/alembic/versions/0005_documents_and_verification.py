"""Create citizen_documents, scheme_document_requirements, and document_verifications tables for Module 5.

Revision ID: 0005_documents_verification
Revises: 0004_eligibility_analysis
Create Date: 2026-12-17 00:00:00+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0005_documents_verification"
down_revision: Union[str, None] = "0004_eligibility_analysis"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "citizen_documents",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("document_type", sa.String(length=80), nullable=False),
        sa.Column("document_title", sa.String(length=200), nullable=False),
        sa.Column("storage_key", sa.String(length=255), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("issuing_authority", sa.String(length=200), nullable=True),
        sa.Column("issue_date", sa.Date(), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.String(length=40),
            nullable=False,
            server_default="pending_verification",
        ),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key", name="uq_citizen_documents_storage_key"),
    )
    op.create_index("ix_citizen_documents_user_id", "citizen_documents", ["user_id"], unique=False)
    op.create_index("ix_citizen_documents_document_type", "citizen_documents", ["document_type"], unique=False)
    op.create_index("ix_citizen_documents_status", "citizen_documents", ["status"], unique=False)
    op.create_index("ix_citizen_documents_user_type", "citizen_documents", ["user_id", "document_type"], unique=False)
    op.create_index("ix_citizen_documents_user_status", "citizen_documents", ["user_id", "status"], unique=False)

    op.create_table(
        "scheme_document_requirements",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("scheme_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("document_type", sa.String(length=80), nullable=False, server_default="other"),
        sa.Column("document_name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_mandatory", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("accepted_formats", sa.JSON(), nullable=False),
        sa.Column("maximum_file_size", sa.Integer(), nullable=False, server_default="5242880"),
        sa.Column("validity_required", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("official_source_url", sa.Text(), nullable=True),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("instructions", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["scheme_id"], ["schemes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_scheme_document_requirements_scheme_id",
        "scheme_document_requirements",
        ["scheme_id"],
        unique=False,
    )
    op.create_index(
        "ix_scheme_document_requirements_document_type",
        "scheme_document_requirements",
        ["document_type"],
        unique=False,
    )
    op.create_index(
        "ix_scheme_doc_req_scheme_mandatory",
        "scheme_document_requirements",
        ["scheme_id", "is_mandatory"],
        unique=False,
    )

    op.create_table(
        "document_verifications",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("document_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("reviewer_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("verification_status", sa.String(length=40), nullable=False),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("reviewer_notes", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["citizen_documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewer_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_document_verifications_document_id",
        "document_verifications",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_document_verifications_reviewer_id",
        "document_verifications",
        ["reviewer_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_document_verifications_reviewer_id", table_name="document_verifications")
    op.drop_index("ix_document_verifications_document_id", table_name="document_verifications")
    op.drop_table("document_verifications")

    op.drop_index("ix_scheme_doc_req_scheme_mandatory", table_name="scheme_document_requirements")
    op.drop_index(
        "ix_scheme_document_requirements_document_type",
        table_name="scheme_document_requirements",
    )
    op.drop_index(
        "ix_scheme_document_requirements_scheme_id",
        table_name="scheme_document_requirements",
    )
    op.drop_table("scheme_document_requirements")

    op.drop_index("ix_citizen_documents_user_status", table_name="citizen_documents")
    op.drop_index("ix_citizen_documents_user_type", table_name="citizen_documents")
    op.drop_index("ix_citizen_documents_status", table_name="citizen_documents")
    op.drop_index("ix_citizen_documents_document_type", table_name="citizen_documents")
    op.drop_index("ix_citizen_documents_user_id", table_name="citizen_documents")
    op.drop_table("citizen_documents")
