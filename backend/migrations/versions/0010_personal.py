"""Single-administrator personal records, independent of catalog metadata."""
from alembic import op
import sqlalchemy as sa

revision = "0010_personal"
down_revision = "0009_search_indexes"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "personal_records",
        sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("favorite", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("rating", sa.Integer()),
        sa.Column("watch_status", sa.String(20), nullable=False, server_default="untracked"),
        sa.Column("note", sa.Text()),
        sa.Column("personal_tags", sa.JSON(), nullable=False),
        sa.Column("revision", sa.Uuid(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("rating IS NULL OR rating BETWEEN 1 AND 10", name="ck_personal_rating"),
        sa.CheckConstraint("watch_status IN ('untracked','planned','watching','watched','dropped')",
                           name="ck_personal_watch_status"),
    )
    op.create_table(
        "personal_collections",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("name_key", sa.String(300), nullable=False, unique=True),
        sa.Column("description", sa.String(1000)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "personal_collection_items",
        sa.Column("collection_id", sa.Uuid(), sa.ForeignKey("personal_collections.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "personal_follow_people",
        sa.Column("entity_id", sa.Uuid(), sa.ForeignKey("people.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "personal_follow_studios",
        sa.Column("entity_id", sa.Uuid(), sa.ForeignKey("studios.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "personal_follow_series",
        sa.Column("entity_id", sa.Uuid(), sa.ForeignKey("series.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "personal_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("target_type", sa.String(24), nullable=False),
        sa.Column("target_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_personal_favorite", "personal_records", ["favorite","updated_at"])
    op.create_index("ix_personal_watch", "personal_records", ["watch_status","updated_at"])
    op.create_index("ix_personal_items_work", "personal_collection_items", ["work_id"])
    op.create_index("ix_personal_events_time", "personal_events", ["created_at","id"])


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
