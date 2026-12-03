"""user-owned bidirectional calendar connections

Revision ID: c3d4e5f6a7b8
Revises: b7e4d2c1a9f0
Create Date: 2026-11-30 20:00:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "c3d4e5f6a7b8"
down_revision = "b7e4d2c1a9f0"
branch_labels = None
depends_on = None


calendar_provider = sa.Enum(
    "google", "outlook", name="calendarprovider", native_enum=False, length=64
)
calendar_connection_status = sa.Enum(
    "disconnected",
    "pending",
    "connected",
    "error",
    name="calendarconnectionstatus",
    native_enum=False,
    length=64,
)
calendar_sync_direction = sa.Enum(
    "import_only",
    "export_only",
    "bidirectional",
    name="calendarsyncdirection",
    native_enum=False,
    length=64,
)


def upgrade() -> None:
    op.create_table(
        "calendar_connections",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("provider", calendar_provider, nullable=False),
        sa.Column("status", calendar_connection_status, nullable=False),
        sa.Column("account_email", sa.String(length=320), nullable=True),
        sa.Column("calendar_id", sa.String(length=320), nullable=True),
        sa.Column("scopes", sa.JSON(), nullable=False),
        sa.Column(
            "sync_direction",
            calendar_sync_direction,
            server_default="bidirectional",
            nullable=False,
        ),
        sa.Column("client_id_encrypted", sa.Text(), nullable=True),
        sa.Column("client_secret_encrypted", sa.Text(), nullable=True),
        sa.Column("code_verifier_encrypted", sa.Text(), nullable=True),
        sa.Column("redirect_uri", sa.String(length=2000), nullable=True),
        sa.Column("tenant", sa.String(length=120), nullable=True),
        sa.Column("access_token_encrypted", sa.Text(), nullable=True),
        sa.Column("refresh_token_encrypted", sa.Text(), nullable=True),
        sa.Column("token_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("state", sa.String(length=128), nullable=True),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_remote_change_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sync_cursor", sa.Text(), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_calendar_connections_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_connections")),
        sa.UniqueConstraint("user_id", "provider", name="uq_calendar_connections_user_provider"),
    )
    op.create_index(
        "ix_calendar_connections_user_id", "calendar_connections", ["user_id"], unique=False
    )
    op.create_index(
        "ix_calendar_connections_state", "calendar_connections", ["state"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_calendar_connections_state", table_name="calendar_connections")
    op.drop_index("ix_calendar_connections_user_id", table_name="calendar_connections")
    op.drop_table("calendar_connections")
