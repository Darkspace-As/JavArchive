"""Source profiles separate from catalog reference dictionaries."""
from alembic import op
import sqlalchemy as sa

revision = "0004_source_profiles"
down_revision = "0003_plugins"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "source_profiles",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(250), nullable=False),
        sa.Column("plugin_id", sa.String(80), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("authorized", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("authorization_note", sa.String(500), nullable=False),
        sa.Column("mode", sa.String(20), nullable=False),
        sa.Column("fields", sa.JSON(), nullable=False),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("min_interval_seconds", sa.Integer(), nullable=False),
        sa.Column("last_preview_at", sa.DateTime(timezone=True)),
        sa.Column("last_status", sa.String(20)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("min_interval_seconds >= 15 AND min_interval_seconds <= 86400",
                           name="ck_source_interval"),
    )


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
