"""Add PoC auth ownership and service detail fields.

Revision ID: 20260706_0003
Revises: 20260706_0002
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "20260706_0003"
down_revision: str | None = "20260706_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("password_hash", sa.String(length=512), nullable=False),
        sa.Column("display_name", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_is_active", "users", ["is_active"])

    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("access_token", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
    )
    op.create_index(
        "ix_user_sessions_access_token",
        "user_sessions",
        ["access_token"],
        unique=True,
    )
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])
    op.create_index("ix_user_sessions_expires_at", "user_sessions", ["expires_at"])
    op.create_index("ix_user_sessions_is_active", "user_sessions", ["is_active"])

    op.add_column("children", sa.Column("user_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_children_user_id_users",
        "children",
        "users",
        ["user_id"],
        ["id"],
    )
    op.create_index("ix_children_user_id", "children", ["user_id"])

    for table_name in ("welfare_services", "local_programs"):
        op.add_column(
            table_name,
            sa.Column("target_description", sa.String(length=1000), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("official_url", sa.String(length=500), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("contact_phone", sa.String(length=50), nullable=True),
        )


def downgrade() -> None:
    for table_name in ("local_programs", "welfare_services"):
        op.drop_column(table_name, "contact_phone")
        op.drop_column(table_name, "official_url")
        op.drop_column(table_name, "target_description")

    op.drop_index("ix_children_user_id", table_name="children")
    op.drop_constraint("fk_children_user_id_users", "children", type_="foreignkey")
    op.drop_column("children", "user_id")
    op.drop_table("user_sessions")
    op.drop_table("users")
