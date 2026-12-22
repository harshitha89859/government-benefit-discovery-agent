"""Create application_submissions table for Module 8.

Revision ID: 0009_application_submission
Revises: 0008_application_status_tracking
Create Date: 2026-12-17 00:00:00+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0009_application_submission"
down_revision: Union[str, None] = "0008_application_status_tracking"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "application_submissions",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("application_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("citizen_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("scheme_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("portal_name", sa.String(length=200), nullable=False),
        sa.Column("portal_url", sa.Text(), nullable=True),
        sa.Column("reference_number", sa.String(length=120), nullable=False),
        sa.Column("submission_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("acknowledgement_file_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("submission_notes", sa.Text(), nullable=True),
        sa.Column("submission_recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmation_source", sa.String(length=40), nullable=False, server_default="CITIZEN_REPORTED"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["application_id"], ["citizen_applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["citizen_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["scheme_id"], ["schemes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["acknowledgement_file_id"], ["citizen_documents.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("application_id", name="uq_application_submissions_app_id"),
    )
    op.create_index("ix_application_submissions_application_id", "application_submissions", ["application_id"], unique=False)
    op.create_index("ix_application_submissions_citizen_id", "application_submissions", ["citizen_id"], unique=False)
    op.create_index("ix_application_submissions_scheme_id", "application_submissions", ["scheme_id"], unique=False)
    op.create_index("ix_application_submissions_reference_number", "application_submissions", ["reference_number"], unique=False)
    op.create_index("ix_submissions_citizen_recorded", "application_submissions", ["citizen_id", "submission_recorded_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_submissions_citizen_recorded", table_name="application_submissions")
    op.drop_index("ix_application_submissions_reference_number", table_name="application_submissions")
    op.drop_index("ix_application_submissions_scheme_id", table_name="application_submissions")
    op.drop_index("ix_application_submissions_citizen_id", table_name="application_submissions")
    op.drop_index("ix_application_submissions_application_id", table_name="application_submissions")
    op.drop_table("application_submissions")
