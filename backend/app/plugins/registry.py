"""Installed distributions are trusted at build time; approval gates execution, not import."""
import hashlib
import json
import os
from functools import lru_cache
from importlib.metadata import entry_points

from javarchive_sdk import ENTRY_GROUP, Manifest

from app.sources.http_feed import AuthorizedFeed, FEED_ID

from app.sources.tvmaze import TVMAZE, TVMaze

ONLINE = frozenset((FEED_ID, TVMAZE))
OFFICIAL = "javarchive-official-plugins"
CORE_VERSION = (1, 0, 0)
BUILTINS = frozenset(("javarchive.synthetic", "javarchive.json-importer",
                     "javarchive.normalizer", "javarchive.json-exporter", *ONLINE))


def compatible(manifest):
    def version(value):
        return tuple(map(int, value.split(".")))
    return (("network:approved-feed" not in manifest.permissions or manifest.id in ONLINE)
            and version(manifest.min_core_version) <= CORE_VERSION and
            (manifest.max_core_version_exclusive is None or
             CORE_VERSION < version(manifest.max_core_version_exclusive)))


@lru_cache
def inventory():
    approved = {OFFICIAL}
    approved.update(x.strip().lower().replace("_", "-") for x in
                    os.getenv("TRUSTED_PLUGIN_DISTRIBUTIONS", "").split(",") if x.strip())
    found = {}
    for entry in entry_points(group=ENTRY_GROUP):
        distribution = entry.dist.metadata.get("Name", "").lower().replace("_", "-")
        if distribution not in approved:
            continue
        if entry.name in BUILTINS and distribution != OFFICIAL:
            raise RuntimeError("Reserved built-in plugin ID")
        plugin = entry.load()()
        manifest = Manifest.model_validate(plugin.manifest.model_dump())
        if entry.name != manifest.id or manifest.id in found or manifest.id in ONLINE:
            raise RuntimeError("Invalid or duplicate trusted plugin ID")
        found[manifest.id] = (plugin, distribution, entry.dist.version)
    found[FEED_ID] = (AuthorizedFeed(), "core", "1.0.0")
    found[TVMAZE] = (TVMaze(), 'core', '1.0.0')
    return found


def discover():
    return {key: value[0] for key, value in inventory().items()}


def details(plugin):
    _, distribution, version = inventory()[plugin.manifest.id]
    manifest = Manifest.model_validate(plugin.manifest.model_dump())
    fingerprint = hashlib.sha256(json.dumps(
        {"manifest": manifest.model_dump(), "distribution": distribution,
         "distribution_version": version}, sort_keys=True).encode()).hexdigest()
    return {"distribution": distribution, "distribution_version": version,
            "builtin": distribution in (OFFICIAL, "core") and manifest.id in BUILTINS,
            "compatible": compatible(manifest), "fingerprint": fingerprint}
