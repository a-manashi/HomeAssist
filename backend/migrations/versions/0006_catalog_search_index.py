"""Add services.name search index for catalogue search.

Revision ID: 0006_catalog_search_index
Revises: 0005_service_catalogue
Create Date: 2026-11-30

Safe additive migration for existing Phase 3 data.
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0006_catalog_search_index"
down_revision: str | None = "0005_service_catalogue"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index("ix_services_name", "services", ["name"])


def downgrade() -> None:
    op.drop_index("ix_services_name", table_name="services")
