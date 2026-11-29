"""Execute trusted local plugins with bounded runtime and core-owned persistence."""
import json
import os
import subprocess
import signal
import tempfile
import sys
from uuid import uuid4

import sqlalchemy as sa
from fastapi import HTTPException
from javarchive_sdk import PluginResult
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.catalog import service as catalog
from app.catalog.schemas import WorkInput
from app.catalog.tables import plugin_configs, plugin_runs
from app.plugins.registry import discover
from app.sources.http_feed import FEED_ID


def lookup(plugin_id):
    plugin = discover().get(plugin_id)
    if plugin is None:
        raise HTTPException(404, "Unknown or unavailable plugin")
    return plugin


def settings_for(db, plugin_id):
    row = db.execute(sa.select(plugin_configs).where(
        plugin_configs.c.plugin_id == plugin_id
    )).mappings().one_or_none()
    return dict(row) if row else {"enabled": False, "config": {}}


def describe(db, plugin):
    manifest = plugin.manifest
    settings = settings_for(db, manifest.id)
    return {
        "manifest": manifest.model_dump(), "enabled": settings["enabled"],
        "config": settings["config"], "config_schema": plugin.config_model.model_json_schema(),
        "input_schema": plugin.input_model.model_json_schema(),
        "source_only": manifest.id == FEED_ID,
    }


def configure(db, plugin_id, enabled, config):
    plugin = lookup(plugin_id)
    try:
        clean = plugin.config_model.model_validate(config).model_dump(mode="json")
    except ValidationError as exc:
        raise HTTPException(422, "Invalid plugin configuration") from exc
    if len(json.dumps(clean).encode()) > 32768:
        raise HTTPException(422, "Plugin configuration too large")
    values = {"enabled": enabled, "config": clean, "updated_at": sa.func.now()}
    try:
        existing = db.execute(plugin_configs.update().where(
            plugin_configs.c.plugin_id == plugin_id
        ).values(**values))
        if existing.rowcount == 0:
            db.execute(plugin_configs.insert().values(plugin_id=plugin_id, **values))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Concurrent configuration change; retry") from exc
    return describe(db, plugin)


def execute(plugin_id, config, payload):
    raw = json.dumps({"id": plugin_id, "config": config, "payload": payload}, ensure_ascii=False)
    if len(raw.encode()) > 1_000_000:
        raise ValueError("Plugin input exceeds size limit")
    # No credential environment variables passed. This is NOT a security sandbox.
    env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "TRUSTED_PLUGIN_DISTRIBUTIONS")
           if k in os.environ}
    if plugin_id == FEED_ID and "JAVARCHIVE_HTTP_FEEDS" in os.environ:
        env["JAVARCHIVE_HTTP_FEEDS"] = os.environ["JAVARCHIVE_HTTP_FEEDS"]
    # Regular files allow the runner's RLIMIT_FSIZE to bound stdout during execution.
    # Linux deployment only; approved code is still trusted, not sandboxed.
    if os.name != "posix":
        raise ValueError("Plugin execution requires a POSIX host")
    command = [sys.executable, "-m", "app.plugins.runner"]
    with tempfile.TemporaryFile() as stdin, tempfile.TemporaryFile() as stdout:
        stdin.write(raw.encode())
        stdin.seek(0)
        with subprocess.Popen(command, stdin=stdin, stdout=stdout, stderr=subprocess.DEVNULL,
                              env=env, start_new_session=True) as process:
            try:
                code = process.wait(timeout=15)
            finally:
                # Terminate residual children in the dedicated process group.
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            if code:
                raise subprocess.CalledProcessError(code, command)
        stdout.seek(0)
        result = stdout.read(2_000_001)
        if len(result) > 2_000_000:
            raise ValueError("Plugin output exceeds size limit")
        return PluginResult.model_validate_json(result)


def finish(db, run_id, status, **values):
    db.execute(plugin_runs.update().where(plugin_runs.c.id == run_id).values(
        status=status, finished_at=sa.func.now(), **values
    ))
    db.commit()


def run(db, plugin_id, payload, mode):
    plugin = lookup(plugin_id)
    if plugin_id == FEED_ID:
        raise HTTPException(409, "Use an authorized source profile for online provider runs")
    state = settings_for(db, plugin_id)
    if not state["enabled"]:
        raise HTTPException(409, "Enable plugin first")
    try:
        config = plugin.config_model.model_validate(state["config"]).model_dump(mode="json")
        payload = plugin.input_model.model_validate(payload).model_dump(mode="json")
    except ValidationError as exc:
        raise HTTPException(422, "Invalid plugin input or configuration") from exc
    run_id = uuid4()
    db.execute(plugin_runs.insert().values(
        id=run_id, plugin_id=plugin_id, plugin_version=plugin.manifest.version,
        mode=mode, status="running"
    ))
    db.commit()
    try:
        result = execute(plugin_id, config, payload)
        rows = [WorkInput.model_validate(row.model_dump()) for row in result.works]
        # The core validates every draft and owns all DB operations.
        stats = {"created": 0, "skipped": 0}
        if mode == "import":
            stats = catalog.import_batch(db, rows, commit=False)
        finish(db, run_id, "succeeded", produced=len(rows), **stats)
        return {"run_id": run_id, "produced": len(rows), **stats,
                "works": [row.model_dump(mode="json") for row in rows] if mode == "preview" else []}
    except Exception as exc:
        db.rollback()
        message = "Plugin execution or catalog validation failed"
        if isinstance(exc, subprocess.TimeoutExpired):
            message = "Plugin execution timed out"
        finish(db, run_id, "failed", error=message)
        raise HTTPException(422, message) from exc
