"""Record administrative status changes in login history."""

import sqlalchemy as sa
from alembic import op

revision = "0004_admin_status_audit"
down_revision = "0003_user_token_version"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("login_history", sa.Column("actor_user_id", sa.BigInteger(), nullable=True))
    op.add_column("login_history", sa.Column("previous_status", sa.String(32), nullable=True))
    op.add_column("login_history", sa.Column("new_status", sa.String(32), nullable=True))


def downgrade() -> None:
    op.drop_column("login_history", "new_status")
    op.drop_column("login_history", "previous_status")
    op.drop_column("login_history", "actor_user_id")
