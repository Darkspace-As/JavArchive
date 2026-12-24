"""Catalog persistence schema; UUIDs are allocated by the service."""
import sqlalchemy as sa

metadata = sa.MetaData()

people = sa.Table(
    "people", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("name", sa.String(250), nullable=False),
    sa.Column("name_key", sa.String(500), nullable=False, unique=True),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
)

studios = sa.Table(
    "studios", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("name", sa.String(250), nullable=False),
    sa.Column("name_key", sa.String(500), nullable=False, unique=True),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
)

publishers = sa.Table(
    "publishers", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("name", sa.String(250), nullable=False),
    sa.Column("name_key", sa.String(500), nullable=False, unique=True),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
)

series = sa.Table(
    "series", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("name", sa.String(250), nullable=False),
    sa.Column("name_key", sa.String(500), nullable=False, unique=True),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
)

tags = sa.Table(
    "tags", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("name", sa.String(250), nullable=False),
    sa.Column("name_key", sa.String(500), nullable=False, unique=True),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
)

sources = sa.Table(
    "sources", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("name", sa.String(250), nullable=False),
    sa.Column("name_key", sa.String(500), nullable=False, unique=True),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
)

works = sa.Table(
    "works", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("title", sa.String(500), nullable=False),
    sa.Column("release_date", sa.Date(), nullable=True),
    sa.Column("duration_minutes", sa.Integer(), nullable=True),
    sa.Column("description", sa.Text(), nullable=True),
    sa.Column("studio_id", sa.Uuid(), sa.ForeignKey("studios.id", ondelete="RESTRICT")),
    sa.Column("publisher_id", sa.Uuid(), sa.ForeignKey("publishers.id", ondelete="RESTRICT")),
    sa.Column("series_id", sa.Uuid(), sa.ForeignKey("series.id", ondelete="RESTRICT")),
    sa.Column("source_id", sa.Uuid(), sa.ForeignKey("sources.id", ondelete="RESTRICT")),
    sa.Column("source_reference", sa.String(500)),
    sa.Column("archived", sa.Boolean(), nullable=False, server_default=sa.false()),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.CheckConstraint("duration_minutes IS NULL OR duration_minutes > 0", name="ck_works_duration"),
)

work_identifiers = sa.Table(
    "work_identifiers", metadata,
    sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"), primary_key=True),
    sa.Column("namespace", sa.String(80), nullable=False),
    sa.Column("value", sa.String(160), nullable=False),
    sa.UniqueConstraint("namespace", "value", name="uq_work_identifier"),
)

work_people = sa.Table(
    "work_people", metadata,
    sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"), primary_key=True),
    sa.Column("entity_id", sa.Uuid(), sa.ForeignKey("people.id", ondelete="RESTRICT"), primary_key=True),
)

work_tags = sa.Table(
    "work_tags", metadata,
    sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"), primary_key=True),
    sa.Column("entity_id", sa.Uuid(), sa.ForeignKey("tags.id", ondelete="RESTRICT"), primary_key=True),
)

metadata_history = sa.Table(
    "metadata_history", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"), nullable=False),
    sa.Column("action", sa.String(20), nullable=False),
    sa.Column("snapshot", sa.JSON(), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
)
sa.Index("ix_works_release_date", works.c.release_date)
sa.Index("ix_works_archived", works.c.archived)
sa.Index("ix_history_work", metadata_history.c.work_id)
sa.Index("ix_work_people_entity", work_people.c.entity_id)
sa.Index("ix_work_tags_entity", work_tags.c.entity_id)
REFERENCE_TABLES = {table.name: table for table in (people, studios, publishers, series, tags, sources)}

admin_sessions = sa.Table(
    "admin_sessions", metadata,
    sa.Column("token_hash", sa.String(64), primary_key=True),
    sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
)
sa.Index("ix_admin_sessions_expiry", admin_sessions.c.expires_at)

plugin_configs = sa.Table(
    "plugin_configs", metadata,
    sa.Column("plugin_id", sa.String(80), primary_key=True),
    sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
    sa.Column("config", sa.JSON(), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
)

plugin_runs = sa.Table(
    "plugin_runs", metadata,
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
sa.Index("ix_plugin_runs_plugin", plugin_runs.c.plugin_id, plugin_runs.c.started_at)

source_profiles = sa.Table(
    "source_profiles", metadata,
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
    sa.Column("last_collection_at", sa.DateTime(timezone=True)),
    sa.Column("sync_cursor", sa.String(500)),
    sa.Column("sync_key", sa.String(64)),
    sa.Column("priority", sa.Integer(), nullable=False, server_default="50"),
    sa.Column("merge_policy", sa.String(20), nullable=False, server_default="fill_only"),
    sa.Column("last_status", sa.String(20)),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.CheckConstraint("min_interval_seconds >= 15 AND min_interval_seconds <= 86400",
                       name="ck_source_interval"),
)

collection_tasks = sa.Table(
    "collection_tasks", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("source_id", sa.Uuid(), sa.ForeignKey("source_profiles.id", ondelete="RESTRICT"), nullable=False),
    sa.Column("identifier", sa.String(160)),
    sa.Column("profile_hash", sa.String(64), nullable=False),
    sa.Column("error_code", sa.String(32)),
    sa.Column("retry_of", sa.Uuid(), sa.ForeignKey("collection_tasks.id", ondelete="RESTRICT")),
    sa.Column("last_attempt_at", sa.DateTime(timezone=True)),
    sa.Column("updated", sa.Integer(), nullable=False, server_default="0"),
    sa.Column("conflicts", sa.Integer(), nullable=False, server_default="0"),
    sa.Column("trigger", sa.String(12), nullable=False, server_default="manual"),
    sa.Column("status", sa.String(20), nullable=False),
    sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
    sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("lease_until", sa.DateTime(timezone=True)),
    sa.Column("claim_token", sa.Uuid()),
    sa.Column("produced", sa.Integer(), nullable=False, server_default="0"),
    sa.Column("created", sa.Integer(), nullable=False, server_default="0"),
    sa.Column("skipped", sa.Integer(), nullable=False, server_default="0"),
    sa.Column("error", sa.String(160)),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column("started_at", sa.DateTime(timezone=True)),
    sa.Column("finished_at", sa.DateTime(timezone=True)),
    sa.CheckConstraint("status IN ('pending','running','succeeded','failed','cancelled')", name="ck_task_status"),
)
sa.Index("ix_tasks_ready", collection_tasks.c.status, collection_tasks.c.available_at)
sa.Index("ix_tasks_source", collection_tasks.c.source_id, collection_tasks.c.created_at)

collection_schedules = sa.Table(
    "collection_schedules", metadata,
    sa.Column("source_id", sa.Uuid(), sa.ForeignKey("source_profiles.id", ondelete="RESTRICT"), primary_key=True),
    sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
    sa.Column("interval_seconds", sa.Integer(), nullable=False),
    sa.Column("next_run_at", sa.DateTime(timezone=True)),
    sa.Column("last_dispatch_at", sa.DateTime(timezone=True)),
    sa.Column("last_status", sa.String(32)),
    sa.CheckConstraint("interval_seconds BETWEEN 60 AND 604800", name="ck_schedule_interval"),
)
sa.Index("ix_schedules_due", collection_schedules.c.enabled, collection_schedules.c.next_run_at)

field_provenance = sa.Table(
    "field_provenance", metadata,
    sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"), primary_key=True),
    sa.Column("field", sa.String(32), primary_key=True),
    sa.Column("origin", sa.String(16), nullable=False),
    sa.Column("source_profile_id", sa.Uuid(), sa.ForeignKey("source_profiles.id", ondelete="RESTRICT")),
    sa.Column("task_id", sa.Uuid(), sa.ForeignKey("collection_tasks.id", ondelete="RESTRICT")),
    sa.Column("priority", sa.Integer()),
    sa.Column("locked", sa.Boolean(), nullable=False),
    sa.Column("revision", sa.Uuid(), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
)

merge_conflicts = sa.Table(
    "merge_conflicts", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"), nullable=False),
    sa.Column("field", sa.String(32), nullable=False),
    sa.Column("source_profile_id", sa.Uuid(), sa.ForeignKey("source_profiles.id", ondelete="RESTRICT"), nullable=False),
    sa.Column("task_id", sa.Uuid(), sa.ForeignKey("collection_tasks.id", ondelete="RESTRICT"), nullable=False),
    sa.Column("current_value", sa.JSON(), nullable=True),
    sa.Column("proposed_value", sa.JSON(), nullable=False),
    sa.Column("base_token", sa.String(64), nullable=False),
    sa.Column("fingerprint", sa.String(64), nullable=False, unique=True),
    sa.Column("reason", sa.String(32), nullable=False),
    sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column("resolved_at", sa.DateTime(timezone=True)),
)
sa.Index("ix_merge_conflicts_status", merge_conflicts.c.status, merge_conflicts.c.created_at)

task_events = sa.Table(
    "task_events", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("task_id", sa.Uuid(), sa.ForeignKey("collection_tasks.id", ondelete="RESTRICT"), nullable=False),
    sa.Column("event", sa.String(32), nullable=False),
    sa.Column("attempt", sa.Integer(), nullable=False),
    sa.Column("message", sa.String(160), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
)
sa.Index("ix_task_events_task", task_events.c.task_id, task_events.c.created_at)

sa.Index("ix_works_release_order", works.c.archived, works.c.release_date, works.c.id)
sa.Index("ix_works_updated_order", works.c.archived, works.c.updated_at, works.c.id)
sa.Index("ix_works_created_order", works.c.archived, works.c.created_at, works.c.id)
sa.Index("ix_works_studio", works.c.studio_id)
sa.Index("ix_works_publisher", works.c.publisher_id)
sa.Index("ix_works_series", works.c.series_id)
sa.Index("ix_works_source", works.c.source_id)
sa.Index("ix_identifier_value", work_identifiers.c.value)

personal_records = sa.Table(
    "personal_records", metadata,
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

personal_collections = sa.Table(
    "personal_collections", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("name", sa.String(100), nullable=False),
    sa.Column("name_key", sa.String(300), nullable=False, unique=True),
    sa.Column("description", sa.String(1000)),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
)

personal_collection_items = sa.Table(
    "personal_collection_items", metadata,
    sa.Column("collection_id", sa.Uuid(), sa.ForeignKey("personal_collections.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"), primary_key=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
)

personal_follow_people = sa.Table(
    "personal_follow_people", metadata,
    sa.Column("entity_id", sa.Uuid(), sa.ForeignKey("people.id", ondelete="RESTRICT"), primary_key=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
)

personal_follow_studios = sa.Table(
    "personal_follow_studios", metadata,
    sa.Column("entity_id", sa.Uuid(), sa.ForeignKey("studios.id", ondelete="RESTRICT"), primary_key=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
)

personal_follow_series = sa.Table(
    "personal_follow_series", metadata,
    sa.Column("entity_id", sa.Uuid(), sa.ForeignKey("series.id", ondelete="RESTRICT"), primary_key=True),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
)

personal_events = sa.Table(
    "personal_events", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("action", sa.String(32), nullable=False),
    sa.Column("target_type", sa.String(24), nullable=False),
    sa.Column("target_id", sa.Uuid(), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
)
sa.Index("ix_personal_favorite", personal_records.c.favorite, personal_records.c.updated_at)
sa.Index("ix_personal_watch", personal_records.c.watch_status, personal_records.c.updated_at)
sa.Index("ix_personal_items_work", personal_collection_items.c.work_id)
sa.Index("ix_personal_events_time", personal_events.c.created_at, personal_events.c.id)

security_events = sa.Table(
    "security_events", metadata,
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("event", sa.String(32), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
)

service_heartbeats = sa.Table(
    "service_heartbeats", metadata,
    sa.Column("service", sa.String(24), primary_key=True),
    sa.Column("seen_at", sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("service IN ('worker','scheduler')", name="ck_heartbeat_service"),
)
sa.Index("ix_security_events_time", security_events.c.created_at, security_events.c.id)

works_aliases = sa.Table(
    "works_aliases", metadata,
    sa.Column("entity_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("language", sa.String(12), primary_key=True),
    sa.Column("name_key", sa.String(500), primary_key=True),
    sa.Column("name", sa.String(500), nullable=False),
)
sa.Index("ix_works_aliases_key", works_aliases.c.name_key)

people_aliases = sa.Table(
    "people_aliases", metadata,
    sa.Column("entity_id", sa.Uuid(), sa.ForeignKey("people.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("language", sa.String(12), primary_key=True),
    sa.Column("name_key", sa.String(500), primary_key=True),
    sa.Column("name", sa.String(500), nullable=False),
)
sa.Index("ix_people_aliases_key", people_aliases.c.name_key)

studios_aliases = sa.Table(
    "studios_aliases", metadata,
    sa.Column("entity_id", sa.Uuid(), sa.ForeignKey("studios.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("language", sa.String(12), primary_key=True),
    sa.Column("name_key", sa.String(500), primary_key=True),
    sa.Column("name", sa.String(500), nullable=False),
)
sa.Index("ix_studios_aliases_key", studios_aliases.c.name_key)

work_covers = sa.Table(
    "work_covers", metadata,
    sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("content", sa.LargeBinary(), nullable=False),
    sa.Column("sha256", sa.String(64), nullable=False),
    sa.Column("width", sa.Integer(), nullable=False),
    sa.Column("height", sa.Integer(), nullable=False),
    sa.Column("authorization_note", sa.String(500), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
)

plugin_approvals = sa.Table(
    "plugin_approvals", metadata,
    sa.Column("plugin_id", sa.String(80), primary_key=True),
    sa.Column("fingerprint", sa.String(64), nullable=False),
    sa.Column("approved_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
)

# Explicit, private viewing diary. No automatic browser or source tracking.
personal_viewings = sa.Table(
    "personal_viewings", metadata,
    sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"),
              primary_key=True),
    sa.Column("id", sa.Uuid(), primary_key=True),
    sa.Column("viewed_on", sa.Date(), nullable=False),
)
sa.Index("ix_personal_viewings_work_date", personal_viewings.c.work_id,
         personal_viewings.c.viewed_on, personal_viewings.c.id)
