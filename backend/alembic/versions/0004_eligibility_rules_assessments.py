"""Create scheme_eligibility_rules, eligibility_assessments, and eligibility_assessment_details tables for Module 4.

Revision ID: 0004_eligibility_analysis
Revises: 0003_schemes_and_rag
Create Date: 2026-12-16 01:00:00+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004_eligibility_analysis"
down_revision: Union[str, None] = "0003_schemes_and_rag"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "scheme_eligibility_rules",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("scheme_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("criterion_name", sa.String(length=200), nullable=False),
        sa.Column("criterion_description", sa.Text(), nullable=True),
        sa.Column("criterion_category", sa.String(length=80), nullable=False),
        sa.Column("profile_field", sa.String(length=120), nullable=False),
        sa.Column("operator", sa.String(length=40), nullable=False),
        sa.Column("expected_value", sa.JSON(), nullable=True),
        sa.Column("is_mandatory", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("condition_group", sa.String(length=64), nullable=False, server_default="default"),
        sa.Column("logical_operator", sa.String(length=8), nullable=False, server_default="AND"),
        sa.Column("official_source_url", sa.Text(), nullable=False),
        sa.Column(
            "verification_status",
            sa.String(length=40),
            nullable=False,
            server_default="verified",
        ),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rule_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["scheme_id"], ["schemes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_scheme_eligibility_rules_scheme_id",
        "scheme_eligibility_rules",
        ["scheme_id"],
        unique=False,
    )
    op.create_index(
        "ix_scheme_eligibility_rules_criterion_category",
        "scheme_eligibility_rules",
        ["criterion_category"],
        unique=False,
    )
    op.create_index(
        "ix_scheme_eligibility_rules_verification_status",
        "scheme_eligibility_rules",
        ["verification_status"],
        unique=False,
    )
    op.create_index(
        "ix_eligibility_rules_scheme_group",
        "scheme_eligibility_rules",
        ["scheme_id", "condition_group"],
        unique=False,
    )

    op.create_table(
        "eligibility_assessments",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("scheme_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("overall_result", sa.String(length=40), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("rule_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("summary", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["scheme_id"], ["schemes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_eligibility_assessments_user_id",
        "eligibility_assessments",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_eligibility_assessments_scheme_id",
        "eligibility_assessments",
        ["scheme_id"],
        unique=False,
    )
    op.create_index(
        "ix_eligibility_assessments_overall_result",
        "eligibility_assessments",
        ["overall_result"],
        unique=False,
    )
    op.create_index(
        "ix_eligibility_assessments_user_evaluated",
        "eligibility_assessments",
        ["user_id", "evaluated_at"],
        unique=False,
    )

    op.create_table(
        "eligibility_assessment_details",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("assessment_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("criterion_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("criterion_name", sa.String(length=200), nullable=False),
        sa.Column("criterion_category", sa.String(length=80), nullable=False),
        sa.Column("profile_field", sa.String(length=120), nullable=False),
        sa.Column("actual_value", sa.JSON(), nullable=True),
        sa.Column("expected_value", sa.JSON(), nullable=True),
        sa.Column("operator", sa.String(length=40), nullable=False),
        sa.Column("is_mandatory", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("evaluation_result", sa.String(length=40), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["assessment_id"], ["eligibility_assessments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["criterion_id"],
            ["scheme_eligibility_rules.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_eligibility_assessment_details_assessment_id",
        "eligibility_assessment_details",
        ["assessment_id"],
        unique=False,
    )
    op.create_index(
        "ix_eligibility_assessment_details_criterion_id",
        "eligibility_assessment_details",
        ["criterion_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_eligibility_assessment_details_criterion_id",
        table_name="eligibility_assessment_details",
    )
    op.drop_index(
        "ix_eligibility_assessment_details_assessment_id",
        table_name="eligibility_assessment_details",
    )
    op.drop_table("eligibility_assessment_details")

    op.drop_index(
        "ix_eligibility_assessments_user_evaluated",
        table_name="eligibility_assessments",
    )
    op.drop_index(
        "ix_eligibility_assessments_overall_result",
        table_name="eligibility_assessments",
    )
    op.drop_index(
        "ix_eligibility_assessments_scheme_id",
        table_name="eligibility_assessments",
    )
    op.drop_index(
        "ix_eligibility_assessments_user_id",
        table_name="eligibility_assessments",
    )
    op.drop_table("eligibility_assessments")

    op.drop_index("ix_eligibility_rules_scheme_group", table_name="scheme_eligibility_rules")
    op.drop_index(
        "ix_scheme_eligibility_rules_verification_status",
        table_name="scheme_eligibility_rules",
    )
    op.drop_index(
        "ix_scheme_eligibility_rules_criterion_category",
        table_name="scheme_eligibility_rules",
    )
    op.drop_index(
        "ix_scheme_eligibility_rules_scheme_id",
        table_name="scheme_eligibility_rules",
    )
    op.drop_table("scheme_eligibility_rules")
