"""Cursor identity binds progress to provider version and dataset configuration."""
import hashlib
import json

from app.sources import http_feed
from app.plugins.registry import details


def identity(row, plugin):
    values = {k: row[k] for k in ("plugin_id", "config", "fields")}
    values["version"] = plugin.manifest.version
    if not details(plugin)["builtin"]:
        values["plugin_fingerprint"] = details(plugin)["fingerprint"]
    if plugin.manifest.id == http_feed.FEED_ID:
        values["endpoint_binding"] = http_feed.binding(row["config"])
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def current(row, plugin):
    return row["sync_cursor"] if row["sync_key"] == identity(row, plugin) else None
