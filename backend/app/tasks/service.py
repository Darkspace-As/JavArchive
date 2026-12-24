"""Persistent queue for approved metadata providers.

Row locks protect claims and source configuration on PostgreSQL. Catalog inserts
and task completion commit in one transaction. Online providers are explicitly allowlisted.
"""
import hashlib
import json
from subprocess import TimeoutExpired, CalledProcessError
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import sqlalchemy as sa
from fastapi import HTTPException
from javarchive_sdk import ProviderRequest
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from app.catalog.merge import merge_batch
from app.catalog.schemas import WorkInput
from app.catalog.tables import collection_tasks as tasks
from app.catalog.tables import source_profiles, plugin_configs, task_events
from app.plugins import service as plugins
from app.sources import service as sources
from app.sources.cursor import current, identity
from app.sources import http_feed, tvmaze
from app.plugins.registry import ONLINE

LEASE_SECONDS = 60
MAX_ATTEMPTS = 3
PUBLIC = [c for c in tasks.c if c.name not in {"profile_hash", "claim_token", "lease_until"}]


def utc(value=None):
    if value is None:
        return datetime.now(timezone.utc)
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def profile_hash(row):
    values = {k: row[k] for k in ("plugin_id", "mode", "fields", "config",
                                  "enabled", "authorized", "authorization_note",
                                  "min_interval_seconds", "priority", "merge_policy")}
    from app.plugins.registry import details
    values["plugin_fingerprint"] = details(plugins.lookup(row["plugin_id"]))["fingerprint"]
    if row["plugin_id"] == http_feed.FEED_ID:
        try:
            values["endpoint_binding"] = http_feed.binding(row["config"])
        except (ValueError, TypeError) as exc:
            raise HTTPException(422, "Feed registry changed or invalid") from exc
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def validate(db, row, identifier, *, lock_plugin=False):
    if not row["enabled"] or not row["authorized"] or not row["authorization_note"].strip():
        raise HTTPException(409, "Enable and authorize source first")
    if row["plugin_id"] == tvmaze.TVMAZE and not tvmaze.SHOW_ID.fullmatch(identifier or ""):
        raise HTTPException(422, "Select one TVmaze numeric ID from preview")
    plugin = plugins.lookup(row["plugin_id"])
    query = sa.select(plugin_configs.c.enabled).where(
        plugin_configs.c.plugin_id == row["plugin_id"])
    if lock_plugin:
        query = query.with_for_update()
    if not db.scalar(query):
        raise HTTPException(409, "Enable provider plugin first")
    plugins.require_approval(db, plugin)
    caps = sources.capabilities(plugin)
    if (not sources.allowed(plugin) or row["mode"] not in ("full", "lookup", "incremental")
            or row["mode"] not in caps.modes or not set(row["fields"]).issubset(caps.fields)):
        raise HTTPException(422, "Unsupported provider capabilities")
    sources.validate_binding(plugin, row["config"], row["min_interval_seconds"])
    if (row["mode"] == "lookup") != bool(identifier and identifier.strip()):
        raise HTTPException(422, "Lookup requires identifier; full mode forbids it")
    try:
        request = ProviderRequest(mode=row["mode"], identifier=identifier,
                                  cursor=current(row, plugin) if row["mode"] == "incremental" else None)
        payload = plugin.input_model.model_validate(
            request.model_dump(exclude_none=True)).model_dump(mode="json")
        config = plugin.config_model.model_validate(row["config"]).model_dump(mode="json")
    except ValidationError as exc:
        raise HTTPException(422, "Invalid provider configuration or request") from exc
    return config, payload


def listing():
    return sa.select(*PUBLIC, source_profiles.c.name.label("source_name")).join(
        source_profiles, tasks.c.source_id == source_profiles.c.id)


def detail(db, task_id):
    row = db.execute(listing().where(tasks.c.id == task_id)).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Task not found")
    return dict(row)


def event(db, task_id, kind, attempt, message):
    db.execute(task_events.insert().values(id=uuid4(), task_id=task_id, event=kind,
               attempt=attempt, message=message))


def enqueue_locked(db, row, identifier, trigger="manual", retry_of=None):
    source_id = row["id"]
    validate(db, row, identifier)
    if db.scalar(sa.select(tasks.c.id).where(
        tasks.c.source_id == source_id, tasks.c.status.in_(["pending", "running"])
    ).limit(1)):
        raise HTTPException(409, "Source already has an active task")
    task_id = uuid4()
    db.execute(tasks.insert().values(id=task_id, source_id=source_id,
               identifier=identifier, profile_hash=profile_hash(row),
               status="pending", available_at=utc(), trigger=trigger, retry_of=retry_of))
    event(db, task_id, "queued", 0, "Task queued")
    return task_id


def enqueue(db, source_id, identifier):
    row = sources.get(db, source_id, lock=True)
    task_id = enqueue_locked(db, row, identifier)
    db.commit()
    return detail(db, task_id)


def claim(db, now=None):
    now = utc(now)
    # Interrupted jobs are reclaimable after their lease. Exhausted jobs fail visibly.
    row = db.execute(sa.select(tasks).where(sa.or_(
        sa.and_(tasks.c.status == "pending", tasks.c.available_at <= now),
        sa.and_(tasks.c.status == "running", tasks.c.lease_until <= now)
    )).order_by(tasks.c.available_at, tasks.c.id).limit(1).with_for_update(
        skip_locked=True)).mappings().one_or_none()
    if not row:
        db.rollback()
        return None
    if row["attempts"] >= MAX_ATTEMPTS:
        db.execute(tasks.update().where(tasks.c.id == row["id"]).values(
            status="failed", error="Interrupted too many times", error_code="interrupted", finished_at=now,
            lease_until=None, claim_token=None))
        event(db, row["id"], "failed", row["attempts"], "Interrupted too many times")
        db.commit()
        return None
    token = uuid4()
    db.execute(tasks.update().where(tasks.c.id == row["id"]).values(
        status="running", claim_token=token, lease_until=now+timedelta(seconds=LEASE_SECONDS),
        attempts=row["attempts"]+1, started_at=now, error=None, error_code=None))
    event(db, row["id"], "reclaimed" if row["status"] == "running" else "claimed",
          row["attempts"]+1, "Worker acquired task")
    db.commit()
    return row["id"], token


def fail(db, task_id, token, code, message, *, retryable=False, minimum_delay=0):
    db.rollback()
    row = db.execute(sa.select(tasks).where(tasks.c.id == task_id,
        tasks.c.claim_token == token, tasks.c.status == "running")
        .with_for_update()).mappings().one_or_none()
    if row is None:
        db.rollback()
        return
    now = utc()
    retry = retryable and row["attempts"] < MAX_ATTEMPTS
    values = dict(status="pending" if retry else "failed", error=message, error_code=code,
                  finished_at=None if retry else now, claim_token=None, lease_until=None,
                  last_attempt_at=now)
    if retry:
        delay = max(minimum_delay, 30 * 2 ** (row["attempts"] - 1))
        values["available_at"] = now + timedelta(seconds=delay)
    db.execute(tasks.update().where(tasks.c.id == task_id).values(**values))
    event(db, task_id, "retry_scheduled" if retry else "failed", row["attempts"], message)
    db.commit()


def cancel(db, task_id):
    # Never interrupt an executing transaction. A pending or not-yet-executing
    # claimed job may be fenced; locked running jobs fail fast.
    row = db.execute(sa.select(tasks).where(tasks.c.id == task_id)
                     .with_for_update(skip_locked=True)).mappings().one_or_none()
    if row is None:
        if db.scalar(sa.select(tasks.c.id).where(tasks.c.id == task_id)):
            raise HTTPException(409, "Task is currently executing; cannot cancel")
        raise HTTPException(404, "Task not found")
    if row["status"] not in ("pending", "running"):
        raise HTTPException(409, "Task already finished")
    db.execute(tasks.update().where(tasks.c.id == task_id).values(
        status="cancelled", claim_token=None, lease_until=None, finished_at=utc(),
        error=None, error_code=None))
    event(db, task_id, "cancelled", row["attempts"], "Cancelled by administrator")
    db.commit()
    return detail(db, task_id)


def retry(db, task_id):
    old = detail(db, task_id)
    if old["status"] not in ("failed", "cancelled"):
        raise HTTPException(409, "Only failed or cancelled tasks can be retried")
    source = sources.get(db, old["source_id"], lock=True)
    new = enqueue_locked(db, source, old["identifier"], retry_of=task_id)
    db.commit()
    return detail(db, new)


def execute_claim(db, task_id, token):
    job = db.execute(sa.select(tasks).where(tasks.c.id == task_id,
        tasks.c.claim_token == token, tasks.c.status == "running").with_for_update()
    ).mappings().one_or_none()
    if not job:
        db.rollback()
        return
    minimum_delay = 0
    try:
        row = sources.get(db, job["source_id"], lock=True)
        minimum_delay = row["min_interval_seconds"]
        if profile_hash(row) != job["profile_hash"]:
            raise HTTPException(409, "Source configuration changed; submit a new task")
        config, payload = validate(db, row, job["identifier"], lock_plugin=True)
        now = utc()
        next_time = now
        for key in ("last_preview_at", "last_collection_at"):
            if row[key]:
                next_time = max(next_time, utc(row[key]) +
                                timedelta(seconds=row["min_interval_seconds"]))
        if row["last_status"] == "running" and row["last_preview_at"]:
            next_time = max(next_time, utc(row["last_preview_at"])+timedelta(seconds=30))
        if row["plugin_id"] in ONLINE:
            recent = db.scalar(sa.select(sa.func.max(tasks.c.last_attempt_at)).where(
                tasks.c.source_id == row["id"]))
            if recent:
                next_time = max(next_time, utc(recent) + timedelta(seconds=minimum_delay))
        if job["last_attempt_at"]:
            next_time = max(next_time, utc(job["last_attempt_at"]) +
                            timedelta(seconds=minimum_delay))
        if next_time > now:
            db.execute(tasks.update().where(tasks.c.id == task_id).values(
                status="pending", available_at=next_time, attempts=job["attempts"]-1,
                claim_token=None, lease_until=None))
            event(db, task_id, "deferred", job["attempts"], "Source minimum interval")
            db.commit()
            return
        # Hold source and task locks during the bounded plugin call and transaction.
        # Preview cannot begin while the worker owns the source row.
        db.execute(tasks.update().where(tasks.c.id == task_id).values(last_attempt_at=now))
        result = plugins.execute(row["plugin_id"], config, payload)
        allowed = {"namespace", "identifier", "title", *row["fields"]}
        records = [WorkInput.model_validate(draft.model_dump(include=allowed))
                   for draft in result.works]
        values = {"last_collection_at": now}
        if row["mode"] == "incremental":
            plugin = plugins.lookup(row["plugin_id"])
            previous = current(row, plugin)
            if result.next_cursor is None or (records and result.next_cursor == previous):
                raise ValueError("Incremental provider returned invalid cursor")
            values.update(sync_cursor=result.next_cursor, sync_key=identity(row, plugin))
        stats = merge_batch(db, records, row, task_id)
        db.execute(source_profiles.update().where(
            source_profiles.c.id == row["id"]).values(**values))
        db.execute(tasks.update().where(tasks.c.id == task_id).values(
            status="succeeded", produced=len(records), **stats, finished_at=utc(),
            claim_token=None, lease_until=None))
        event(db, task_id, "succeeded", job["attempts"], "Metadata transaction committed")
        db.commit()
    except TimeoutExpired:
        fail(db, task_id, token, "timeout", "Provider timed out", retryable=True,
             minimum_delay=minimum_delay)
    except OperationalError:
        fail(db, task_id, token, "database", "Database operation failed", retryable=True,
             minimum_delay=minimum_delay)
    except HTTPException as exc:
        fail(db, task_id, token, "validation" if exc.status_code in (409, 422) else "unavailable",
             "Source configuration changed or validation failed" if exc.status_code in (409, 422)
             else "Source or provider unavailable")
    except CalledProcessError as exc:
        transient = (exc.returncode in (http_feed.TRANSIENT_EXIT, http_feed.RATE_LIMIT_EXIT)
                     and row["plugin_id"] in ONLINE)
        if transient and exc.returncode == http_feed.RATE_LIMIT_EXIT:
            minimum_delay = max(minimum_delay, 300)
        fail(db, task_id, token, "feed_temporary" if transient else "plugin_exit",
             "Temporary feed failure" if transient else "Provider process failed",
             retryable=transient, minimum_delay=minimum_delay)
    except (ValueError, ValidationError):
        fail(db, task_id, token, "invalid_output", "Provider output invalid")
    except Exception:
        fail(db, task_id, token, "internal", "Provider execution or database import failed")
