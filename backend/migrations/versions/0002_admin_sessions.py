"""Persistent single-admin sessions."""
from alembic import op
import sqlalchemy as sa

revision = "0002_admin_sessions"
down_revision = "0001_catalog"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "admin_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_admin_sessions_expiry", "admin_sessions", ["expires_at"])


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
