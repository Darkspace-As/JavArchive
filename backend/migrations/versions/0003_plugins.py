"""Plugin configuration and execution history."""
from alembic import op
import sqlalchemy as sa

revision = "0003_plugins"
down_revision = "0002_admin_sessions"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "plugin_configs",
        sa.Column("plugin_id", sa.String(80), primary_key=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "plugin_runs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("plugin_id", sa.String(80), nullable=False),
        sa.Column("plugin_version", sa.String(32), nullable=False),
        sa.Column("mode", sa.String(12), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("produced", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("skipped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error", sa.String(160)),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_plugin_runs_plugin", "plugin_runs", ["plugin_id", "started_at"])


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
