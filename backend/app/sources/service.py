"""Source configuration and bounded previews; no catalog writes."""
import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import sqlalchemy as sa
from fastapi import HTTPException
from javarchive_sdk import ProviderCapabilities, ProviderRequest
from pydantic import ValidationError

from app.catalog.schemas import WorkInput
from app.catalog.tables import source_profiles as table
from app.catalog.tables import collection_tasks
from app.plugins import service as plugins
from app.plugins.registry import discover, ONLINE
from app.sources.tvmaze import TVMAZE
from subprocess import CalledProcessError, TimeoutExpired
from app.sources.cursor import current
from app.sources import http_feed


def capabilities(plugin):
    raw = getattr(plugin, "capabilities", None)
    if plugin.manifest.kind != "provider" or raw is None:
        return None
    return ProviderCapabilities.model_validate(raw)


def allowed(plugin):
    caps = capabilities(plugin)
    return bool(caps and (caps.offline or plugin.manifest.id in ONLINE))


def validate_binding(plugin, config, interval):
    if plugin.manifest.id == http_feed.FEED_ID:
        try:
            http_feed.binding(config)
        except (ValueError, TypeError) as exc:
            raise HTTPException(422, "Feed not approved or server registry invalid") from exc
        if interval < http_feed.MIN_INTERVAL:
            raise HTTPException(422, "Online feed interval must be at least 60 seconds")


def available():
    result = []
    for plugin in discover().values():
        caps = capabilities(plugin)
        if allowed(plugin):
            aliases = []
            if plugin.manifest.id == http_feed.FEED_ID:
                try:
                    aliases = sorted(http_feed.endpoints())
                except (ValueError, TypeError):
                    continue
                if not aliases:
                    continue
            result.append({"manifest": plugin.manifest.model_dump(),
                           "capabilities": caps.model_dump(), "feed_aliases": aliases,
                           "config_schema": plugin.config_model.model_json_schema()})
    return result


def get(db, source_id, *, lock=False):
    stmt = sa.select(table).where(table.c.id == source_id)
    if lock:
        stmt = stmt.with_for_update()
    row = db.execute(stmt).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Source profile not found")
    return dict(row)


def validate(body):
    plugin = plugins.lookup(body.plugin_id)
    caps = capabilities(plugin)
    if not allowed(plugin):
        raise HTTPException(422, "Provider not supported")
    if body.mode not in caps.modes or not set(body.fields).issubset(caps.fields):
        raise HTTPException(422, "Provider does not support selected mode or fields")
    try:
        clean = plugin.config_model.model_validate(body.config).model_dump(mode="json")
    except ValidationError as exc:
        raise HTTPException(422, "Invalid provider configuration") from exc
    if body.enabled or plugin.manifest.id != http_feed.FEED_ID:
        validate_binding(plugin, clean, body.min_interval_seconds)
    if len(json.dumps(clean).encode()) > 32768:
        raise HTTPException(422, "Provider configuration too large")
    return clean


def save(db, body, source_id=None):
    clean = validate(body)
    values = body.model_dump(mode="json")
    values["config"] = clean
    if body.plugin_id == TVMAZE:
        if "source_reference" not in body.fields:
            raise HTTPException(422, "Include source_reference for TVmaze attribution")
        if db.get_bind().dialect.name == "postgresql":
            db.execute(sa.text("SELECT pg_advisory_xact_lock(672704)"))
        existing = db.scalar(sa.select(table.c.id).where(table.c.plugin_id == TVMAZE))
        if existing and existing != source_id:
            raise HTTPException(409, "Reuse the existing TVmaze profile")
    if body.plugin_id == http_feed.FEED_ID:
        # Serialize alias assignment in PostgreSQL. One profile per feed alias.
        if db.get_bind().dialect.name == "postgresql":
            db.execute(sa.text("SELECT pg_advisory_xact_lock(672703)"))
        others = db.execute(sa.select(table.c.id, table.c.config).where(
            table.c.plugin_id == http_feed.FEED_ID)).mappings()
        if any(r["id"] != source_id and r["config"].get("feed") == clean["feed"] for r in others):
            raise HTTPException(409, "Feed alias already has a source profile")
    if source_id is None:
        source_id = uuid4()
        db.execute(table.insert().values(id=source_id, **values))
    else:
        get(db, source_id)
        updated = db.execute(table.update().where(
            table.c.id == source_id,
            sa.or_(table.c.last_status.is_(None), table.c.last_status != "running",
                   table.c.last_preview_at <= datetime.now(timezone.utc) - timedelta(seconds=30))
        ).values(**values))
        if updated.rowcount != 1:
            raise HTTPException(409, "Preview is running")
    db.commit()
    return get(db, source_id)


def preview(db, source_id, request):
    row = get(db, source_id, lock=True)
    if not row["enabled"] or not row["authorized"]:
        raise HTTPException(409, "Enable and authorize source first")
    plugin = plugins.lookup(row["plugin_id"])
    if not plugins.settings_for(db, row["plugin_id"])["enabled"]:
        raise HTTPException(409, "Enable provider plugin first")
    caps = capabilities(plugin)
    if (not allowed(plugin) or row["mode"] not in caps.modes
            or not set(row["fields"]).issubset(caps.fields)):
        raise HTTPException(422, "Unsupported provider or mode")
    validate_binding(plugin, row["config"], row["min_interval_seconds"])
    if row["mode"] == "lookup" and not request.identifier:
        raise HTTPException(422, "Identifier required")
    if row["mode"] != "lookup" and request.identifier:
        raise HTTPException(422, "Identifier only allowed for lookup")
    try:
        payload = ProviderRequest(mode=row["mode"], identifier=request.identifier,
                                  cursor=current(row, plugin) if row["mode"] == "incremental" else None)
        payload = plugin.input_model.model_validate(
            payload.model_dump(exclude_none=True)
        ).model_dump(mode="json")
        config = plugin.config_model.model_validate(row["config"]).model_dump(mode="json")
    except ValidationError as exc:
        raise HTTPException(422, "Provider input or configuration invalid") from exc
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=row["min_interval_seconds"])
    if row["plugin_id"] in ONLINE:
        recent = db.scalar(sa.select(sa.func.max(collection_tasks.c.last_attempt_at)).where(
            collection_tasks.c.source_id == source_id))
        if recent and (recent if recent.tzinfo else recent.replace(tzinfo=timezone.utc)) > cutoff:
            db.rollback()
            raise HTTPException(429, "Source request interval has not elapsed")
    acquired = db.execute(table.update().where(
        table.c.id == source_id, table.c.enabled.is_(True), table.c.authorized.is_(True),
        sa.or_(table.c.last_preview_at.is_(None), table.c.last_preview_at <= cutoff),
        sa.or_(table.c.last_collection_at.is_(None), table.c.last_collection_at <= cutoff),
        sa.or_(table.c.last_status.is_(None), table.c.last_status != "running",
               table.c.last_preview_at <= now - timedelta(seconds=30))
    ).values(last_preview_at=now, last_status="running"))
    if acquired.rowcount != 1:
        db.rollback()
        raise HTTPException(429, "Source preview interval has not elapsed")
    db.commit()
    failure = HTTPException(422, "Source preview failed")
    try:
        result = plugins.execute(row["plugin_id"], config, payload)
        if not plugins.settings_for(db, row["plugin_id"])["enabled"]:
            raise ValueError("Plugin disabled during preview")
        selected_fields = {"namespace", "identifier", "title", *row["fields"]}
        works = []
        for draft in result.works:
            data = draft.model_dump(include=selected_fields)
            validated = WorkInput.model_validate(data)
            works.append(validated.model_dump(mode="json", include=selected_fields))
        status = "succeeded"
    except (CalledProcessError, TimeoutExpired) as exc:
        status, works = "failed", []
        code = getattr(exc, "returncode", None)
        if code == http_feed.RATE_LIMIT_EXIT:
            failure = HTTPException(429, "Provider rate limit")
        elif code == http_feed.TRANSIENT_EXIT or isinstance(exc, TimeoutExpired):
            failure = HTTPException(503, "Provider temporarily unavailable")
    except Exception:
        status = "failed"
        works = []
    db.execute(table.update().where(table.c.id == source_id,
                                   table.c.last_preview_at == now).values(last_status=status))
    db.commit()
    if status == "failed":
        raise failure
    return {"produced": len(works), "works": works, "offline": caps.offline}
