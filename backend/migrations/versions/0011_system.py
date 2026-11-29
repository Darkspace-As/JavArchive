"""System heartbeat and security event records."""
from alembic import op
import sqlalchemy as sa

revision = "0011_system"
down_revision = "0010_personal"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "security_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("event", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "service_heartbeats",
        sa.Column("service", sa.String(24), primary_key=True),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("service IN ('worker','scheduler')", name="ck_heartbeat_service"),
    )
    op.create_index("ix_security_events_time", "security_events", ["created_at", "id"])


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
