"""Cursor identity binds progress to provider version and dataset configuration."""
import hashlib
import json


def identity(row, plugin):
    values = {k: row[k] for k in ("plugin_id", "config", "fields")}
    values["version"] = plugin.manifest.version
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def current(row, plugin):
    return row["sync_cursor"] if row["sync_key"] == identity(row, plugin) else None
