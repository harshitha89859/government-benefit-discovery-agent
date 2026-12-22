"""Create citizen_profiles and family_details tables for Module 2.

Revision ID: 0002_citizen_profiles_family
Revises: 0001_initial_auth
Create Date: 2026-12-16 00:00:00+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_citizen_profiles_family"
down_revision: Union[str, None] = "0001_initial_auth"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "citizen_profiles",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=False),
        sa.Column("gender", sa.String(length=32), nullable=True),
        sa.Column("marital_status", sa.String(length=32), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=False),
        sa.Column("district", sa.String(length=100), nullable=False),
        sa.Column("mandal", sa.String(length=100), nullable=True),
        sa.Column("village_or_city", sa.String(length=120), nullable=True),
        sa.Column("pincode", sa.String(length=10), nullable=False),
        sa.Column("residential_address", sa.Text(), nullable=True),
        sa.Column("highest_qualification", sa.String(length=64), nullable=True),
        sa.Column("current_education_status", sa.String(length=64), nullable=True),
        sa.Column("course_name", sa.String(length=150), nullable=True),
        sa.Column("institution_name", sa.String(length=200), nullable=True),
        sa.Column("completion_year", sa.Integer(), nullable=True),
        sa.Column("currently_studying", sa.Boolean(), nullable=True),
        sa.Column("occupation_category", sa.String(length=64), nullable=True),
        sa.Column("occupation", sa.String(length=120), nullable=True),
        sa.Column("employment_status", sa.String(length=64), nullable=True),
        sa.Column("organization_name", sa.String(length=200), nullable=True),
        sa.Column("monthly_income", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("annual_personal_income", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("annual_family_income", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("income_source", sa.String(length=64), nullable=True),
        sa.Column("income_category", sa.String(length=64), nullable=True),
        sa.Column(
            "income_disclosure_status",
            sa.String(length=32),
            nullable=False,
            server_default="disclosed",
        ),
        sa.Column("profile_completion", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", name="uq_citizen_profiles_user_id"),
    )
    op.create_index("ix_citizen_profiles_user_id", "citizen_profiles", ["user_id"], unique=True)
    op.create_index("ix_citizen_profiles_state", "citizen_profiles", ["state"], unique=False)
    op.create_index("ix_citizen_profiles_district", "citizen_profiles", ["district"], unique=False)
    op.create_index("ix_citizen_profiles_pincode", "citizen_profiles", ["pincode"], unique=False)
    op.create_index(
        "ix_citizen_profiles_occupation_category",
        "citizen_profiles",
        ["occupation_category"],
        unique=False,
    )
    op.create_index(
        "ix_citizen_profiles_state_district",
        "citizen_profiles",
        ["state", "district"],
        unique=False,
    )

    op.create_table(
        "family_details",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("profile_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("relationship", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=True),
        sa.Column("age", sa.Integer(), nullable=True),
        sa.Column("occupation", sa.String(length=120), nullable=True),
        sa.Column("income", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("dependency_status", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["profile_id"], ["citizen_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_family_details_profile_id", "family_details", ["profile_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_family_details_profile_id", table_name="family_details")
    op.drop_table("family_details")
    op.drop_index("ix_citizen_profiles_state_district", table_name="citizen_profiles")
    op.drop_index("ix_citizen_profiles_occupation_category", table_name="citizen_profiles")
    op.drop_index("ix_citizen_profiles_pincode", table_name="citizen_profiles")
    op.drop_index("ix_citizen_profiles_district", table_name="citizen_profiles")
    op.drop_index("ix_citizen_profiles_state", table_name="citizen_profiles")
    op.drop_index("ix_citizen_profiles_user_id", table_name="citizen_profiles")
    op.drop_table("citizen_profiles")
