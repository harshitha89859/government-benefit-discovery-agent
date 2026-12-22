"""Create scheme_application_forms, scheme_application_form_fields, and citizen_applications tables for Module 7.

Revision ID: 0007_application_autofill
Revises: 0006_ocr_document_processing
Create Date: 2026-12-17 00:00:00+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0007_application_autofill"
down_revision: Union[str, None] = "0006_ocr_document_processing"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "scheme_application_forms",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("scheme_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("form_name", sa.String(length=200), nullable=False),
        sa.Column("form_description", sa.Text(), nullable=True),
        sa.Column("sections", sa.JSON(), nullable=False),
        sa.Column("form_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["scheme_id"], ["schemes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("scheme_id", name="uq_scheme_application_forms_scheme_id"),
    )
    op.create_index("ix_scheme_application_forms_scheme_id", "scheme_application_forms", ["scheme_id"], unique=False)
    op.create_index("ix_scheme_application_forms_is_active", "scheme_application_forms", ["is_active"], unique=False)

    op.create_table(
        "scheme_application_form_fields",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("form_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("section_key", sa.String(length=80), nullable=False),
        sa.Column("field_key", sa.String(length=100), nullable=False),
        sa.Column("field_label", sa.String(length=200), nullable=False),
        sa.Column("field_type", sa.String(length=40), nullable=False, server_default="text"),
        sa.Column("is_required", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("instructions", sa.Text(), nullable=True),
        sa.Column("options", sa.JSON(), nullable=True),
        sa.Column("profile_mapping_key", sa.String(length=120), nullable=True),
        sa.Column("ocr_mapping_key", sa.String(length=120), nullable=True),
        sa.Column("ocr_document_type", sa.String(length=80), nullable=True),
        sa.Column("validation_rules", sa.JSON(), nullable=True),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["form_id"], ["scheme_application_forms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("form_id", "field_key", name="uq_form_field_key"),
    )
    op.create_index("ix_scheme_application_form_fields_form_id", "scheme_application_form_fields", ["form_id"], unique=False)
    op.create_index("ix_form_fields_form_order", "scheme_application_form_fields", ["form_id", "display_order"], unique=False)

    op.create_table(
        "citizen_applications",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("scheme_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("form_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="DRAFT"),
        sa.Column("field_values", sa.JSON(), nullable=False),
        sa.Column("field_sources", sa.JSON(), nullable=False),
        sa.Column("validation_summary", sa.JSON(), nullable=False),
        sa.Column("completion_percentage", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("citizen_acknowledged", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["scheme_id"], ["schemes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["form_id"], ["scheme_application_forms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_citizen_applications_user_id", "citizen_applications", ["user_id"], unique=False)
    op.create_index("ix_citizen_applications_scheme_id", "citizen_applications", ["scheme_id"], unique=False)
    op.create_index("ix_citizen_applications_form_id", "citizen_applications", ["form_id"], unique=False)
    op.create_index("ix_citizen_applications_status", "citizen_applications", ["status"], unique=False)
    op.create_index("ix_citizen_applications_updated_at", "citizen_applications", ["updated_at"], unique=False)
    op.create_index("ix_citizen_applications_user_scheme", "citizen_applications", ["user_id", "scheme_id"], unique=False)
    op.create_index("ix_citizen_applications_user_updated", "citizen_applications", ["user_id", "updated_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_citizen_applications_user_updated", table_name="citizen_applications")
    op.drop_index("ix_citizen_applications_user_scheme", table_name="citizen_applications")
    op.drop_index("ix_citizen_applications_updated_at", table_name="citizen_applications")
    op.drop_index("ix_citizen_applications_status", table_name="citizen_applications")
    op.drop_index("ix_citizen_applications_form_id", table_name="citizen_applications")
    op.drop_index("ix_citizen_applications_scheme_id", table_name="citizen_applications")
    op.drop_index("ix_citizen_applications_user_id", table_name="citizen_applications")
    op.drop_table("citizen_applications")

    op.drop_index("ix_form_fields_form_order", table_name="scheme_application_form_fields")
    op.drop_index("ix_scheme_application_form_fields_form_id", table_name="scheme_application_form_fields")
    op.drop_table("scheme_application_form_fields")

    op.drop_index("ix_scheme_application_forms_is_active", table_name="scheme_application_forms")
    op.drop_index("ix_scheme_application_forms_scheme_id", table_name="scheme_application_forms")
    op.drop_table("scheme_application_forms")
