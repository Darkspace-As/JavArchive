"""Explicit approvals for trusted third-party plugin versions."""
from alembic import op
import sqlalchemy as sa

revision = "0013_plugin_approvals"
down_revision = "0012_enrichment"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "plugin_approvals",
        sa.Column("plugin_id", sa.String(80), primary_key=True),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
