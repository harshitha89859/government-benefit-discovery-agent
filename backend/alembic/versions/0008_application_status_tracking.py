"""Create application_tracking_records, application_status_history, and application_notifications tables for Module 9.

Revision ID: 0008_application_status_tracking
Revises: 0007_application_autofill
Create Date: 2026-12-17 00:00:00+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0008_application_status_tracking"
down_revision: Union[str, None] = "0007_application_autofill"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "application_tracking_records",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("application_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("citizen_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("tracking_reference", sa.String(length=120), nullable=True),
        sa.Column("submission_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("tracking_source", sa.String(length=40), nullable=False, server_default="CITIZEN_REPORTED"),
        sa.Column("verification_status", sa.String(length=40), nullable=False, server_default="CITIZEN_REPORTED"),
        sa.Column("current_status", sa.String(length=50), nullable=False, server_default="SUBMITTED"),
        sa.Column("status_description", sa.Text(), nullable=True),
        sa.Column("additional_info_request", sa.JSON(), nullable=True),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_successful_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_sync_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["application_id"], ["citizen_applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["citizen_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("application_id", name="uq_tracking_application_id"),
    )
    op.create_index("ix_application_tracking_records_application_id", "application_tracking_records", ["application_id"], unique=False)
    op.create_index("ix_application_tracking_records_citizen_id", "application_tracking_records", ["citizen_id"], unique=False)
    op.create_index("ix_application_tracking_records_tracking_reference", "application_tracking_records", ["tracking_reference"], unique=False)
    op.create_index("ix_application_tracking_records_current_status", "application_tracking_records", ["current_status"], unique=False)
    op.create_index("ix_application_tracking_records_updated_at", "application_tracking_records", ["updated_at"], unique=False)
    op.create_index("ix_tracking_citizen_status", "application_tracking_records", ["citizen_id", "current_status"], unique=False)
    op.create_index("ix_tracking_citizen_updated", "application_tracking_records", ["citizen_id", "updated_at"], unique=False)

    op.create_table(
        "application_status_history",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("application_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("previous_status", sa.String(length=50), nullable=True),
        sa.Column("new_status", sa.String(length=50), nullable=False),
        sa.Column("event_title", sa.String(length=200), nullable=False),
        sa.Column("status_description", sa.Text(), nullable=True),
        sa.Column("update_source", sa.String(length=40), nullable=False),
        sa.Column("verification_status", sa.String(length=40), nullable=False),
        sa.Column("updated_by", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["application_id"], ["citizen_applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_application_status_history_application_id", "application_status_history", ["application_id"], unique=False)
    op.create_index("ix_application_status_history_new_status", "application_status_history", ["new_status"], unique=False)
    op.create_index("ix_application_status_history_updated_at", "application_status_history", ["updated_at"], unique=False)
    op.create_index("ix_status_history_app_updated", "application_status_history", ["application_id", "updated_at"], unique=False)

    op.create_table(
        "application_notifications",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("citizen_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("application_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("notification_type", sa.String(length=50), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["citizen_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["application_id"], ["citizen_applications.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_application_notifications_citizen_id", "application_notifications", ["citizen_id"], unique=False)
    op.create_index("ix_application_notifications_application_id", "application_notifications", ["application_id"], unique=False)
    op.create_index("ix_application_notifications_notification_type", "application_notifications", ["notification_type"], unique=False)
    op.create_index("ix_application_notifications_is_read", "application_notifications", ["is_read"], unique=False)
    op.create_index("ix_application_notifications_created_at", "application_notifications", ["created_at"], unique=False)
    op.create_index("ix_notifications_citizen_read", "application_notifications", ["citizen_id", "is_read"], unique=False)
    op.create_index("ix_notifications_citizen_created", "application_notifications", ["citizen_id", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_notifications_citizen_created", table_name="application_notifications")
    op.drop_index("ix_notifications_citizen_read", table_name="application_notifications")
    op.drop_index("ix_application_notifications_created_at", table_name="application_notifications")
    op.drop_index("ix_application_notifications_is_read", table_name="application_notifications")
    op.drop_index("ix_application_notifications_notification_type", table_name="application_notifications")
    op.drop_index("ix_application_notifications_application_id", table_name="application_notifications")
    op.drop_index("ix_application_notifications_citizen_id", table_name="application_notifications")
    op.drop_table("application_notifications")

    op.drop_index("ix_status_history_app_updated", table_name="application_status_history")
    op.drop_index("ix_application_status_history_updated_at", table_name="application_status_history")
    op.drop_index("ix_application_status_history_new_status", table_name="application_status_history")
    op.drop_index("ix_application_status_history_application_id", table_name="application_status_history")
    op.drop_table("application_status_history")

    op.drop_index("ix_tracking_citizen_updated", table_name="application_tracking_records")
    op.drop_index("ix_tracking_citizen_status", table_name="application_tracking_records")
    op.drop_index("ix_application_tracking_records_updated_at", table_name="application_tracking_records")
    op.drop_index("ix_application_tracking_records_current_status", table_name="application_tracking_records")
    op.drop_index("ix_application_tracking_records_tracking_reference", table_name="application_tracking_records")
    op.drop_index("ix_application_tracking_records_citizen_id", table_name="application_tracking_records")
    op.drop_index("ix_application_tracking_records_application_id", table_name="application_tracking_records")
    op.drop_table("application_tracking_records")
