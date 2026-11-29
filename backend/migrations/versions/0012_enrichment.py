"""Independent aliases and private cover storage; PostgreSQL trigram indexes."""
from alembic import op
import sqlalchemy as sa

revision = "0012_enrichment"
down_revision = "0011_system"
branch_labels = None
depends_on = None


def upgrade():
    for kind in ("works", "people", "studios"):
        op.create_table(
            kind + "_aliases",
            sa.Column("entity_id", sa.Uuid(), sa.ForeignKey(kind + ".id", ondelete="CASCADE"),
                      primary_key=True),
            sa.Column("language", sa.String(12), primary_key=True),
            sa.Column("name_key", sa.String(500), primary_key=True),
            sa.Column("name", sa.String(500), nullable=False),
        )
        op.create_index("ix_" + kind + "_aliases_key", kind + "_aliases", ["name_key"])
    op.create_table(
        "work_covers",
        sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("authorization_note", sa.String(500), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE INDEX ix_works_title_trgm ON works USING gin (lower(title) gin_trgm_ops)")
    op.execute("CREATE INDEX ix_works_description_trgm ON works USING gin (lower(description) gin_trgm_ops)")
    op.execute("CREATE INDEX ix_identifier_trgm ON work_identifiers USING gin (value gin_trgm_ops)")
    for kind in ("works", "people", "studios"):
        op.execute(f"CREATE INDEX ix_{kind}_alias_trgm ON {kind}_aliases USING gin (name_key gin_trgm_ops)")


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
