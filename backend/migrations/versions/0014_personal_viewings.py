"""Add explicit private viewing diary without rewriting existing records."""
from alembic import op
import sqlalchemy as sa

revision = "0014_personal_viewings"
down_revision = "0013_plugin_approvals"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "personal_viewings",
        sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"),
                  primary_key=True),
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("viewed_on", sa.Date(), nullable=False),
    )
    op.create_index("ix_personal_viewings_work_date", "personal_viewings",
                    ["work_id", "viewed_on", "id"])


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
