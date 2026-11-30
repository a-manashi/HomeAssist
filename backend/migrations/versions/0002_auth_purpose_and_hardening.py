"""Add auth_purpose to refresh tokens for privileged session boundary.

Revision ID: 0002_auth_purpose_and_hardening
Revises: 0001_auth_user_management
Create Date: 2026-11-30

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_auth_purpose_and_hardening"
down_revision: str | None = "0001_auth_user_management"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "refresh_tokens",
        sa.Column(
            "auth_purpose",
            sa.String(length=64),
            nullable=False,
            server_default="customer_login",
        ),
    )
    op.create_index(
        "ix_refresh_tokens_auth_purpose",
        "refresh_tokens",
        ["auth_purpose"],
    )


def downgrade() -> None:
    op.drop_index("ix_refresh_tokens_auth_purpose", table_name="refresh_tokens")
    op.drop_column("refresh_tokens", "auth_purpose")
