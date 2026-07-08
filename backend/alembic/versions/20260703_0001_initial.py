"""Initial PoC schema.

Revision ID: 20260703_0001
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "20260703_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _create_service_table(table_name: str) -> None:
    op.create_table(
        table_name,
        sa.Column("source_id", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("provider", sa.String(length=100), nullable=False),
        sa.Column("region", sa.String(length=50), nullable=False),
        sa.Column("min_age_months", sa.Integer(), nullable=False),
        sa.Column("max_age_months", sa.Integer(), nullable=False),
        sa.Column("household_conditions", sa.JSON(), nullable=False),
        sa.Column("application_start", sa.Date(), nullable=False),
        sa.Column("application_end", sa.Date(), nullable=False),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("review_status", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.CheckConstraint(
            "min_age_months >= 0",
            name=f"ck_{table_name}_min_age_nonnegative",
        ),
        sa.CheckConstraint(
            "max_age_months >= min_age_months",
            name=f"ck_{table_name}_age_range",
        ),
    )
    for column in ("title", "category", "region", "review_status", "status"):
        op.create_index(f"ix_{table_name}_{column}", table_name, [column])
    op.create_index(
        f"ix_{table_name}_source_id",
        table_name,
        ["source_id"],
        unique=True,
    )


def upgrade() -> None:
    op.create_table(
        "children",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nickname", sa.String(length=30), nullable=False),
        sa.Column("birth_date", sa.Date(), nullable=False),
        sa.Column("region", sa.String(length=50), nullable=True),
        sa.Column("household_conditions", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_children_nickname", "children", ["nickname"])
    op.create_index("ix_children_region", "children", ["region"])

    op.create_table(
        "user_condition_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("child_id", sa.Integer(), nullable=False),
        sa.Column("household_conditions", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"]),
    )
    op.create_index(
        "ix_user_condition_profiles_child_id",
        "user_condition_profiles",
        ["child_id"],
        unique=True,
    )

    _create_service_table("welfare_services")
    _create_service_table("local_programs")

    op.create_table(
        "service_match_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("child_id", sa.Integer(), nullable=False),
        sa.Column("welfare_service_id", sa.Integer(), nullable=True),
        sa.Column("local_program_id", sa.Integer(), nullable=True),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(welfare_service_id IS NOT NULL AND local_program_id IS NULL) OR "
            "(welfare_service_id IS NULL AND local_program_id IS NOT NULL)",
            name="ck_service_match_results_one_target",
        ),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"]),
        sa.ForeignKeyConstraint(["local_program_id"], ["local_programs.id"]),
        sa.ForeignKeyConstraint(
            ["welfare_service_id"],
            ["welfare_services.id"],
        ),
    )
    for column in ("child_id", "welfare_service_id", "local_program_id"):
        op.create_index(
            f"ix_service_match_results_{column}",
            "service_match_results",
            [column],
        )


def downgrade() -> None:
    op.drop_table("service_match_results")
    op.drop_table("local_programs")
    op.drop_table("welfare_services")
    op.drop_table("user_condition_profiles")
    op.drop_table("children")
