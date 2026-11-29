"""Discover explicitly approved, installed distributions only."""
import os
from functools import lru_cache
from importlib.metadata import entry_points

from javarchive_sdk import ENTRY_GROUP, Manifest

from app.sources.http_feed import AuthorizedFeed, FEED_ID

OFFICIAL = "javarchive-official-plugins"


@lru_cache
def discover():
    approved = {OFFICIAL}
    approved.update(x.strip().lower().replace("_", "-") for x in
                    os.getenv("TRUSTED_PLUGIN_DISTRIBUTIONS", "").split(",") if x.strip())
    found = {}
    for entry in entry_points(group=ENTRY_GROUP):
        distribution = entry.dist.metadata.get("Name", "").lower().replace("_", "-")
        if distribution not in approved:
            continue
        plugin = entry.load()()
        manifest = Manifest.model_validate(plugin.manifest.model_dump())
        if entry.name != manifest.id or manifest.id in found:
            raise RuntimeError("Invalid or duplicate trusted plugin ID")
        found[manifest.id] = plugin
    if FEED_ID in found:
        raise RuntimeError("Reserved built-in provider ID")
    found[FEED_ID] = AuthorizedFeed()
    return found
