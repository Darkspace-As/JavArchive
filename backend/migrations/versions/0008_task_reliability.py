"""Task retries, cancellation and event history."""
from alembic import op
import sqlalchemy as sa

revision = "0008_task_reliability"
down_revision = "0007_metadata_merge"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("collection_tasks", sa.Column("error_code", sa.String(32)))
    op.add_column("collection_tasks", sa.Column("retry_of", sa.Uuid()))
    op.create_foreign_key("fk_tasks_retry_of", "collection_tasks", "collection_tasks",
                          ["retry_of"], ["id"], ondelete="RESTRICT")
    op.add_column("collection_tasks", sa.Column("last_attempt_at", sa.DateTime(timezone=True)))
    op.drop_constraint("ck_task_status", "collection_tasks", type_="check")
    op.create_check_constraint("ck_task_status", "collection_tasks",
        "status IN ('pending','running','succeeded','failed','cancelled')")
    op.create_table(
        "task_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("task_id", sa.Uuid(), sa.ForeignKey("collection_tasks.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("event", sa.String(32), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("message", sa.String(160), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_task_events_task", "task_events", ["task_id", "created_at"])


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
