"""Add failed login counter and temporary account lock."""

from alembic import op


revision = "20261212_0002"
down_revision = "20261111_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE users "
        "ADD COLUMN failed_login_attempts INTEGER NOT NULL DEFAULT 0, "
        "ADD COLUMN locked_until TIMESTAMPTZ"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE users "
        "DROP COLUMN failed_login_attempts, "
        "DROP COLUMN locked_until"
    )
