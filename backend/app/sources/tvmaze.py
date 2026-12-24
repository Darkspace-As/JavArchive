"""Fixed-origin, credential-free TVmaze show metadata. No images, redirects or HTML fetches."""
import http.client
import json
import re
import ssl
from html.parser import HTMLParser
from urllib.parse import urlencode

from javarchive_sdk import (
    Manifest, PluginResult, ProviderCapabilities, ProviderRequest, StrictModel, WorkDraft,
)

from app.sources.http_feed import FeedRateLimited, FeedTemporaryError, MAX_BYTES

TVMAZE = "javarchive.tvmaze"
SHOW_ID = re.compile(r"[1-9][0-9]{0,8}")


class Config(StrictModel):
    pass


class Summary(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data.strip())


def fetch(path):
    # The only host is compiled into this adapter. No configured URL, proxy or credentials.
    conn = http.client.HTTPSConnection("api.tvmaze.com", timeout=5)
    try:
        conn.request("GET", path, headers={"User-Agent": "JavArchive/1.0 (private catalog)",
                                            "Accept": "application/json",
                                            "Accept-Encoding": "identity"})
        response = conn.getresponse()
        if response.status == 429:
            raise FeedRateLimited()
        if response.status >= 500 or response.status == 408:
            raise FeedTemporaryError()
        if response.status == 404:
            return None
        if (response.status != 200 or response.headers.get_content_type() != "application/json"
                or response.headers.get("Content-Encoding", "identity").lower() != "identity"):
            raise ValueError("TVmaze response rejected")
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError("TVmaze response too large")
        return json.loads(body)
    except ssl.SSLError as exc:
        raise ValueError("TLS failure") from exc
    except (OSError, http.client.HTTPException) as exc:
        raise FeedTemporaryError() from exc
    finally:
        conn.close()


def draft(show):
    key = str(show["id"])
    if not SHOW_ID.fullmatch(key):
        raise ValueError("Invalid TVmaze ID")
    summary = Summary()
    summary.feed(show.get("summary") or "")
    summary.close()
    return WorkDraft(namespace="tvmaze", identifier=key, title=show["name"],
                     release_date=show.get("premiered"), duration_minutes=show.get("runtime") or None,
                     description=" ".join(filter(None, summary.parts)) or None,
                     source_reference="https://www.tvmaze.com/shows/" + key)


class TVMaze:
    manifest = Manifest(id=TVMAZE, name="TVmaze", version="1.0.0", kind="provider",
                        description="Show metadata by TVmaze (CC BY-SA) · https://www.tvmaze.com/api",
                        permissions=["metadata:propose", "network:approved-feed"])
    config_model = Config
    input_model = ProviderRequest
    capabilities = ProviderCapabilities(modes=["lookup"], offline=False,
                                        fields=["release_date", "duration_minutes",
                                                "description", "source_reference"])

    def run(self, config, payload):
        key = (payload.identifier or "").strip()
        if not key or payload.mode != "lookup" or payload.cursor is not None:
            raise ValueError("TVmaze requires a title or ID")
        if SHOW_ID.fullmatch(key):
            result = fetch("/shows/" + key)
            if result is None:
                return PluginResult(works=[])
            item = draft(result)
            if item.identifier != key:
                raise ValueError("Wrong TVmaze show")
            return PluginResult(works=[item])
        # Search is preview only. Commit tasks always carry one explicit numeric ID.
        rows = fetch("/search/shows?" + urlencode({"q": key.removeprefix("?").strip()}))
        if not isinstance(rows, list) or len(rows) > 100:
            raise ValueError("Invalid TVmaze result")
        return PluginResult(works=[draft(row["show"]) for row in rows])
