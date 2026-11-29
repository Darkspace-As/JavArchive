"""Source-specific configuration, bounded offline previews; no scheduled writes."""
import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import sqlalchemy as sa
from fastapi import HTTPException
from javarchive_sdk import ProviderCapabilities, ProviderRequest
from pydantic import ValidationError

from app.catalog.schemas import WorkInput
from app.catalog.tables import source_profiles as table
from app.plugins import service as plugins
from app.plugins.registry import discover
from app.sources.cursor import current


def capabilities(plugin):
    raw = getattr(plugin, "capabilities", None)
    if plugin.manifest.kind != "provider" or raw is None:
        return None
    return ProviderCapabilities.model_validate(raw)


def available():
    result = []
    for plugin in discover().values():
        caps = capabilities(plugin)
        if caps and caps.offline:
            result.append({"manifest": plugin.manifest.model_dump(),
                           "capabilities": caps.model_dump(),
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
    if not caps or not caps.offline:
        raise HTTPException(422, "Only offline-capable providers are supported in this version")
    if body.mode not in caps.modes or not set(body.fields).issubset(caps.fields):
        raise HTTPException(422, "Provider does not support selected mode or fields")
    try:
        clean = plugin.config_model.model_validate(body.config).model_dump(mode="json")
    except ValidationError as exc:
        raise HTTPException(422, "Invalid provider configuration") from exc
    if len(json.dumps(clean).encode()) > 32768:
        raise HTTPException(422, "Provider configuration too large")
    return clean


def save(db, body, source_id=None):
    clean = validate(body)
    values = body.model_dump(mode="json")
    values["config"] = clean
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
    if (not caps or not caps.offline or row["mode"] not in caps.modes
            or not set(row["fields"]).issubset(caps.fields)):
        raise HTTPException(422, "Unsupported provider or mode")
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
    try:
        result = plugins.execute(row["plugin_id"], config, payload)
        allowed = {"namespace", "identifier", "title", *row["fields"]}
        works = []
        for draft in result.works:
            data = draft.model_dump(include=allowed)
            validated = WorkInput.model_validate(data)
            works.append(validated.model_dump(mode="json", include=allowed))
        status = "succeeded"
    except Exception:
        status = "failed"
        works = []
    db.execute(table.update().where(table.c.id == source_id,
                                   table.c.last_preview_at == now).values(last_status=status))
    db.commit()
    if status == "failed":
        raise HTTPException(422, "Source preview failed")
    return {"produced": len(works), "works": works, "offline": True}
