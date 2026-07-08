"""Add service is_active flags.

Revision ID: 20260706_0002
Revises: 20260703_0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "20260706_0002"
down_revision: str | None = "20260703_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for table_name in ("welfare_services", "local_programs"):
        op.add_column(
            table_name,
            sa.Column(
                "is_active",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            ),
        )
        op.create_index(
            f"ix_{table_name}_is_active",
            table_name,
            ["is_active"],
        )


def downgrade() -> None:
    for table_name in ("local_programs", "welfare_services"):
        op.drop_index(f"ix_{table_name}_is_active", table_name=table_name)
        op.drop_column(table_name, "is_active")
