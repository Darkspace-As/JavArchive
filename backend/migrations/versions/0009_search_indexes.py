"""Search indexes, including PostgreSQL simple full-text GIN."""
from alembic import op

revision = "0009_search_indexes"
down_revision = "0008_task_reliability"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index("ix_works_release_order", "works", ["archived","release_date","id"])
    op.create_index("ix_works_updated_order", "works", ["archived","updated_at","id"])
    op.create_index("ix_works_created_order", "works", ["archived","created_at","id"])
    op.create_index("ix_works_studio", "works", ["studio_id"])
    op.create_index("ix_works_publisher", "works", ["publisher_id"])
    op.create_index("ix_works_series", "works", ["series_id"])
    op.create_index("ix_works_source", "works", ["source_id"])
    op.create_index("ix_identifier_value", "work_identifiers", ["value"])
    op.execute("CREATE INDEX ix_works_fulltext ON works USING gin "
               "(to_tsvector('simple'::regconfig, coalesce(title, '') || ' ' || "
               "coalesce(description, '')))")


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
