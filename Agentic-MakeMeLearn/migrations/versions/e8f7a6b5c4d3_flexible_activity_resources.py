"""support flexible activities and per-activity resources

Revision ID: e8f7a6b5c4d3
Revises: d4e5f6a7b8c9
Create Date: 2026-12-01 12:45:00.000000
"""

from __future__ import annotations

# Alembic exposes its operation methods through a dynamic proxy.
# pylint: disable=no-member

from alembic import op
import sqlalchemy as sa


revision = "e8f7a6b5c4d3"
down_revision = "d4e5f6a7b8c9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("activities", schema=None) as batch_op:
        batch_op.alter_column(
            "activity_type",
            existing_type=sa.String(length=64),
            type_=sa.String(length=80),
            existing_nullable=False,
        )
        batch_op.add_column(
            sa.Column(
                "objectives",
                sa.JSON(),
                nullable=False,
                server_default=sa.text("'[]'"),
            )
        )
        batch_op.add_column(
            sa.Column(
                "attributes",
                sa.JSON(),
                nullable=False,
                server_default=sa.text("'{}'"),
            )
        )
        batch_op.add_column(
            sa.Column(
                "resources",
                sa.JSON(),
                nullable=False,
                server_default=sa.text("'[]'"),
            )
        )

    with op.batch_alter_table("roadmaps", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "attributes",
                sa.JSON(),
                nullable=False,
                server_default=sa.text("'{}'"),
            )
        )

    with op.batch_alter_table("roadmap_modules", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "attributes",
                sa.JSON(),
                nullable=False,
                server_default=sa.text("'{}'"),
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("roadmap_modules", schema=None) as batch_op:
        batch_op.drop_column("attributes")

    with op.batch_alter_table("roadmaps", schema=None) as batch_op:
        batch_op.drop_column("attributes")

    with op.batch_alter_table("activities", schema=None) as batch_op:
        batch_op.drop_column("resources")
        batch_op.drop_column("attributes")
        batch_op.drop_column("objectives")
        batch_op.alter_column(
            "activity_type",
            existing_type=sa.String(length=80),
            type_=sa.String(length=64),
            existing_nullable=False,
        )
