"""Built-in authorized JSON feed, not a general-purpose web scraper."""
import hashlib
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
from urllib.parse import urlencode, urlsplit

from javarchive_sdk import (
    Manifest, PluginResult, ProviderCapabilities, ProviderRequest, StrictModel, WorkDraft,
)
from pydantic import Field

FEED_ID = "javarchive.authorized-json"
MAX_BYTES = 1_000_000
MAX_PAGE = 100
MIN_INTERVAL = 60
TRANSIENT_EXIT = 75
RATE_LIMIT_EXIT = 76


class FeedTemporaryError(Exception):
    pass


class FeedRateLimited(FeedTemporaryError):
    pass


class FeedConfig(StrictModel):
    feed: str = Field(default="default", pattern=r"^[a-z][a-z0-9_-]{0,39}$")


def endpoints():
    raw = os.getenv("JAVARCHIVE_HTTP_FEEDS") or "{}"
    if len(raw) > 16000:
        raise ValueError("Feed registry too large")
    values = json.loads(raw)
    if not isinstance(values, dict) or len(values) > 20:
        raise ValueError("Invalid feed registry")
    for alias, url in values.items():
        FeedConfig(feed=alias)
        if not isinstance(url, str) or not 1 <= len(url) <= 500:
            raise ValueError("Invalid feed endpoint")
        if any(ord(c) <= 32 or ord(c) >= 127 for c in url):
            raise ValueError("Invalid feed endpoint")
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.port not in (None, 443)
                or parsed.username is not None or parsed.password is not None
                or parsed.query or parsed.fragment or "?" in url or "#" in url
                or not re.fullmatch(r"[a-zA-Z0-9.-]+", parsed.hostname)
                or "." not in parsed.hostname or parsed.hostname.endswith(".")
                or not re.search(r"[a-z]", parsed.hostname.rsplit(".", 1)[-1])
                or not parsed.path.startswith("/") or parsed.path.startswith("//")
                or "\\" in url or parsed.netloc.lower() not in
                (parsed.hostname, parsed.hostname + ":443")):
            raise ValueError("Only exact HTTPS DNS endpoints without query or credentials")
    return values


def endpoint(config):
    url = endpoints().get(FeedConfig.model_validate(config).feed)
    if url is None:
        raise ValueError("Feed is not configured on server")
    return url


def binding(config):
    return hashlib.sha256(endpoint(config).encode()).hexdigest()


def addresses(host):
    # Resolve once and connect directly to a validated address, not the hostname.
    answers = socket.getaddrinfo(host, 443, family=socket.AF_INET, type=socket.SOCK_STREAM)
    result = []
    for answer in answers:
        addr = ipaddress.ip_address(answer[4][0])
        if (addr.version != 4 or not addr.is_global or addr.is_multicast or addr.is_reserved
                or getattr(addr, "ipv4_mapped", None) is not None
                or getattr(addr, "scope_id", None) is not None):
            raise ValueError("Non-public feed address rejected")
        result.append(str(addr))
    if not result:
        raise FeedTemporaryError("Feed DNS unavailable")
    return list(dict.fromkeys(result))


class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, address):
        super().__init__(host, port=443, timeout=5, context=ssl.create_default_context())
        self.address = address

    def connect(self):
        sock = socket.create_connection((self.address, 443), self.timeout)
        try:
            self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
        except BaseException:
            sock.close()
            raise


def fetch_page(url, cursor):
    parsed = urlsplit(url)
    try:
        address = addresses(parsed.hostname)[0]
        conn = PinnedHTTPS(parsed.hostname, address)
        try:
            params = {"limit": MAX_PAGE}
            if cursor is not None:
                params["cursor"] = cursor
            conn.request("GET", parsed.path + "?" + urlencode(params), headers={
                "Accept": "application/json", "Accept-Encoding": "identity",
                "User-Agent": "JavArchive-authorized-feed/1.0",
            })
            response = conn.getresponse()
            if response.status == 429:
                raise FeedRateLimited("Feed rate limited")
            if response.status in (408, 500, 502, 503, 504):
                raise FeedTemporaryError("Temporary feed response")
            if response.status != 200:
                raise ValueError("Feed response rejected")
            if response.headers.get_content_type() != "application/json":
                raise ValueError("Expected JSON feed")
            if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                raise ValueError("Compressed feed rejected")
            data = response.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ValueError("Feed exceeds response limit")
            return json.loads(data)
        finally:
            conn.close()
    except ssl.SSLError as exc:
        raise ValueError("Feed TLS verification failed") from exc
    except (OSError, http.client.HTTPException) as exc:
        raise FeedTemporaryError("Feed transport failed") from exc


class FeedRecord(StrictModel):
    identifier: str = Field(min_length=1, max_length=160)
    title: str = Field(min_length=1, max_length=500)
    release_date: str | None = Field(default=None, max_length=10)
    duration_minutes: int | None = Field(default=None, gt=0, le=100000)
    description: str | None = Field(default=None, max_length=20000)
    source_reference: str | None = Field(default=None, max_length=500)


class FeedPage(StrictModel):
    works: list[FeedRecord] = Field(max_length=MAX_PAGE)
    next_cursor: str = Field(min_length=1, max_length=500)


class AuthorizedFeed:
    manifest = Manifest(id=FEED_ID, name="Authorized JSON feed", version="1.0.0",
                        kind="provider", description="Server-approved HTTPS JSON metadata feed",
                        permissions=["metadata:propose", "network:approved-feed"])
    config_model = FeedConfig
    input_model = ProviderRequest
    capabilities = ProviderCapabilities(modes=["incremental"], offline=False,
                                        fields=["release_date", "duration_minutes",
                                                "description", "source_reference"])

    def run(self, config, payload):
        if payload.mode != "incremental" or payload.identifier is not None:
            raise ValueError("Feed supports incremental pages only")
        page = FeedPage.model_validate(fetch_page(endpoint(config.model_dump()), payload.cursor))
        if page.works and page.next_cursor == payload.cursor:
            raise ValueError("Nonadvancing cursor")
        namespace = "feed." + config.feed
        return PluginResult(works=[
            WorkDraft(namespace=namespace, **record.model_dump()) for record in page.works
        ], next_cursor=page.next_cursor)
