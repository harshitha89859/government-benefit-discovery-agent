"""Create document_ocr_jobs and document_extracted_data tables for Module 6.

Revision ID: 0006_ocr_document_processing
Revises: 0005_documents_verification
Create Date: 2026-12-17 00:00:00+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0006_ocr_document_processing"
down_revision: Union[str, None] = "0005_documents_verification"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "document_ocr_jobs",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("document_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("document_type", sa.String(length=80), nullable=False),
        sa.Column("ocr_engine", sa.String(length=50), nullable=False, server_default="tesseract"),
        sa.Column("extraction_method", sa.String(length=60), nullable=False, server_default="image_ocr"),
        sa.Column("processing_status", sa.String(length=40), nullable=False, server_default="pending"),
        sa.Column("page_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("preprocessing_steps", sa.JSON(), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column("low_confidence_flag", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("ocr_warnings", sa.JSON(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["citizen_documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_document_ocr_jobs_document_id", "document_ocr_jobs", ["document_id"], unique=False)
    op.create_index("ix_document_ocr_jobs_user_id", "document_ocr_jobs", ["user_id"], unique=False)
    op.create_index("ix_document_ocr_jobs_document_type", "document_ocr_jobs", ["document_type"], unique=False)
    op.create_index("ix_document_ocr_jobs_processing_status", "document_ocr_jobs", ["processing_status"], unique=False)
    op.create_index("ix_document_ocr_jobs_processed_at", "document_ocr_jobs", ["processed_at"], unique=False)
    op.create_index("ix_document_ocr_jobs_doc_processed", "document_ocr_jobs", ["document_id", "processed_at"], unique=False)
    op.create_index("ix_document_ocr_jobs_user_processed", "document_ocr_jobs", ["user_id", "processed_at"], unique=False)

    op.create_table(
        "document_extracted_data",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("ocr_job_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("document_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("document_type", sa.String(length=80), nullable=False),
        sa.Column("raw_extracted_fields", sa.JSON(), nullable=False),
        sa.Column("citizen_edited_fields", sa.JSON(), nullable=False),
        sa.Column("confirmed_fields", sa.JSON(), nullable=True),
        sa.Column("field_metadata", sa.JSON(), nullable=False),
        sa.Column("validation_summary", sa.JSON(), nullable=False),
        sa.Column("review_status", sa.String(length=40), nullable=False, server_default="pending_review"),
        sa.Column("is_confirmed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["ocr_job_id"], ["document_ocr_jobs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["citizen_documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ocr_job_id", name="uq_document_extracted_data_ocr_job_id"),
    )
    op.create_index("ix_document_extracted_data_ocr_job_id", "document_extracted_data", ["ocr_job_id"], unique=False)
    op.create_index("ix_document_extracted_data_document_id", "document_extracted_data", ["document_id"], unique=False)
    op.create_index("ix_document_extracted_data_user_id", "document_extracted_data", ["user_id"], unique=False)
    op.create_index("ix_document_extracted_data_document_type", "document_extracted_data", ["document_type"], unique=False)
    op.create_index("ix_document_extracted_data_review_status", "document_extracted_data", ["review_status"], unique=False)
    op.create_index("ix_document_extracted_data_is_confirmed", "document_extracted_data", ["is_confirmed"], unique=False)
    op.create_index("ix_document_extracted_user_confirmed", "document_extracted_data", ["user_id", "is_confirmed"], unique=False)
    op.create_index("ix_document_extracted_user_type", "document_extracted_data", ["user_id", "document_type"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_document_extracted_user_type", table_name="document_extracted_data")
    op.drop_index("ix_document_extracted_user_confirmed", table_name="document_extracted_data")
    op.drop_index("ix_document_extracted_data_is_confirmed", table_name="document_extracted_data")
    op.drop_index("ix_document_extracted_data_review_status", table_name="document_extracted_data")
    op.drop_index("ix_document_extracted_data_document_type", table_name="document_extracted_data")
    op.drop_index("ix_document_extracted_data_user_id", table_name="document_extracted_data")
    op.drop_index("ix_document_extracted_data_document_id", table_name="document_extracted_data")
    op.drop_index("ix_document_extracted_data_ocr_job_id", table_name="document_extracted_data")
    op.drop_table("document_extracted_data")

    op.drop_index("ix_document_ocr_jobs_user_processed", table_name="document_ocr_jobs")
    op.drop_index("ix_document_ocr_jobs_doc_processed", table_name="document_ocr_jobs")
    op.drop_index("ix_document_ocr_jobs_processed_at", table_name="document_ocr_jobs")
    op.drop_index("ix_document_ocr_jobs_processing_status", table_name="document_ocr_jobs")
    op.drop_index("ix_document_ocr_jobs_document_type", table_name="document_ocr_jobs")
    op.drop_index("ix_document_ocr_jobs_user_id", table_name="document_ocr_jobs")
    op.drop_index("ix_document_ocr_jobs_document_id", table_name="document_ocr_jobs")
    op.drop_table("document_ocr_jobs")
