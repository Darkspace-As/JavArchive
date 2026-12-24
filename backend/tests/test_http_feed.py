import json
import socket
from datetime import timedelta
from email.message import Message
from subprocess import CalledProcessError
from uuid import UUID

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from javarchive_sdk import ProviderRequest
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.catalog.tables import collection_tasks, metadata, source_profiles
from app.database.session import session
from app.main import app
from app.security.auth import require_admin
from app.sources import http_feed as feed
from app.tasks import service as tasks

URL = "https://feeds.example.test/catalog"
CONFIG = {"feed": "fixture"}
ROOT = "/api/v1/source-profiles"
PLUGIN = "/api/v1/plugins/" + feed.FEED_ID


@pytest.fixture
def approved(monkeypatch):
    monkeypatch.setenv("JAVARCHIVE_HTTP_FEEDS", json.dumps({"fixture": URL}))


@pytest.mark.parametrize("url", [
    "http://feeds.example.test/catalog", "https://user:pass@feeds.example.test/catalog",
    "https://feeds.example.test:8443/catalog", "https://feeds.example.test/catalog?token=secret",
    "https://feeds.example.test/catalog#fragment", "https://127.0.0.1/catalog",
])
def test_registry_rejects_unsafe_urls(monkeypatch, url):
    monkeypatch.setenv("JAVARCHIVE_HTTP_FEEDS", json.dumps({"fixture": url}))
    with pytest.raises(ValueError):
        feed.endpoints()


@pytest.mark.parametrize("address", ["127.0.0.1", "10.1.2.3", "169.254.169.254", "224.0.0.1"])
def test_dns_rejects_nonpublic(monkeypatch, address):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **kw: [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 443)),
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, 443)),
    ])
    with pytest.raises(ValueError):
        feed.addresses("feeds.example.test")


def test_feed_response_validation(approved, monkeypatch):
    provider = feed.AuthorizedFeed()
    config = feed.FeedConfig(**CONFIG)
    monkeypatch.setattr(feed, "fetch_page", lambda *a: {
        "works": [{"identifier": "A1", "title": "Synthetic record"}], "next_cursor": "page2"})
    result = provider.run(config, ProviderRequest(mode="incremental"))
    assert result.works[0].namespace == "feed.fixture"
    assert result.next_cursor == "page2"
    with pytest.raises(ValueError):
        provider.run(config, ProviderRequest(mode="incremental", cursor="page2"))
    with pytest.raises(ValueError):
        provider.run(config, ProviderRequest(mode="lookup", identifier="A1"))


@pytest.mark.parametrize("status,encoding,size,error", [
    (302, "identity", 0, ValueError),
    (429, "identity", 0, feed.FeedRateLimited),
    (503, "identity", 0, feed.FeedTemporaryError),
    (200, "gzip", 0, ValueError),
    (200, "identity", feed.MAX_BYTES+1, ValueError),
])
def test_transport_limits(monkeypatch, status, encoding, size, error):
    class Response:
        def __init__(self):
            self.status = status
            self.headers = Message()
            self.headers["Content-Type"] = "application/json"
            self.headers["Content-Encoding"] = encoding

        def read(self, limit):
            assert limit == feed.MAX_BYTES + 1
            return b"x" * size

    class Connection:
        def __init__(self, host, address):
            assert host == "feeds.example.test"
            assert address == "8.8.8.8"

        def request(self, method, path, headers):
            assert method == "GET"
            assert path == "/catalog?limit=100&cursor=x%26y"
            assert "Authorization" not in headers

        def getresponse(self):
            return Response()

        def close(self):
            pass

    monkeypatch.setattr(feed, "addresses", lambda host: ["8.8.8.8"])
    monkeypatch.setattr(feed, "PinnedHTTPS", Connection)
    with pytest.raises(error):
        feed.fetch_page(URL, "x&y")


@pytest.fixture
def client(approved):
    engine = sa.create_engine("sqlite://", poolclass=StaticPool,
                              connect_args={"check_same_thread": False})
    metadata.create_all(engine)

    def override():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[session] = override
    try:
        with TestClient(app, base_url="http://localhost") as c:
            app.dependency_overrides[require_admin] = lambda: "admin"
            yield c, engine
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_authorized_source_two_pages(client, monkeypatch):
    c, engine = client
    body = {"name": "Authorized synthetic feed", "plugin_id": feed.FEED_ID,
            "mode": "incremental", "config": CONFIG, "enabled": True,
            "authorized": True, "authorization_note": "Synthetic fixture"}
    assert c.put(PLUGIN+"/config", json={"enabled": True}).status_code == 200
    assert c.post(PLUGIN+"/run", json={"mode": "preview"}).status_code == 409
    assert c.post(ROOT, json={**body, "config": {"feed": "unknown"}}).status_code == 422
    assert c.post(ROOT, json={**body, "min_interval_seconds": 15}).status_code == 422
    assert c.post(ROOT, json={**body, "authorized": False}).status_code == 422
    response = c.post(ROOT, json=body)
    assert response.status_code == 201, response.text
    source = response.json()
    assert c.post(ROOT, json=body).status_code == 409
    path = ROOT+"/"+source["id"]
    seen = []

    def fetch(url, cursor):
        assert url == URL
        seen.append(cursor)
        n = 1 if cursor is None else 2
        return {"works": [{"identifier": f"A{n}", "title": f"Synthetic {n}"}],
                "next_cursor": str(n)}

    monkeypatch.setattr(feed, "fetch_page", fetch)
    def execute(plugin_id, config, payload):
        assert plugin_id == feed.FEED_ID
        return feed.AuthorizedFeed().run(feed.FeedConfig(**config), ProviderRequest(**payload))
    monkeypatch.setattr("app.plugins.service.execute", execute)
    preview = c.post(path+"/preview", json={})
    assert preview.status_code == 200, preview.text
    assert preview.json()["offline"] is False
    assert c.get(path).json()["sync_cursor"] is None
    assert c.get("/api/v1/stats").json()["works"] == 0
    for n in (1, 2):
        job = c.post("/api/v1/tasks", json={"source_id": source["id"]}).json()
        with Session(engine) as db:
            past = tasks.utc() - timedelta(seconds=120)
            db.execute(source_profiles.update().values(last_preview_at=past, last_collection_at=past))
            db.execute(collection_tasks.update().values(last_attempt_at=past))
            db.commit()
            tasks.execute_claim(db, *tasks.claim(db))
        assert c.get("/api/v1/tasks/"+job["id"]).json()["status"] == "succeeded"
        assert c.get(path).json()["sync_cursor"] == str(n)
        assert c.get("/api/v1/stats").json()["works"] == n
    assert seen == [None, None, "1"]
    job = c.post("/api/v1/tasks", json={"source_id": source["id"]}).json()
    def temporary(*args):
        raise CalledProcessError(feed.RATE_LIMIT_EXIT, ["fixture"])
    monkeypatch.setattr("app.plugins.service.execute", temporary)
    with Session(engine) as db:
        past = tasks.utc() - timedelta(seconds=120)
        db.execute(source_profiles.update().values(last_collection_at=past))
        db.execute(collection_tasks.update().values(last_attempt_at=past))
        db.commit()
        tasks.execute_claim(db, *tasks.claim(db))
        row = tasks.detail(db, UUID(job["id"]))
        assert row["status"] == "pending"
        assert tasks.utc(row["available_at"]) >= tasks.utc() + timedelta(seconds=290)
    assert c.get(path).json()["sync_cursor"] == "2"


def test_tvmaze_preview_only_search_and_selected_id(client, monkeypatch):
    from app.sources import tvmaze as tv

    c, engine = client
    key = tv.TVMAZE
    path = "/api/v1/plugins/" + key
    body = dict(name="TVmaze", plugin_id=key, config={}, mode="lookup", enabled=True,
                authorized=True, authorization_note="Fixture", min_interval_seconds=15,
                fields=["source_reference", "description"])
    assert c.put(path + "/config", json={"enabled": True}).status_code == 200
    assert c.post(path + "/run", json={"mode": "preview"}).status_code == 409
    assert c.post(ROOT, json={**body, "fields": []}).status_code == 422
    result = c.post(ROOT, json=body)
    assert result.status_code == 201
    uid = result.json()["id"]
    assert c.post(ROOT, json=body).status_code == 409
    show = {"id": 12, "name": "Sample", "summary": "<b>Test</b> &amp; more"}
    requests = []

    def fetch(url):
        requests.append(url)
        return [{"show": show}] if url.startswith("/search") else show

    def execute(plugin_id, config, payload):
        assert plugin_id == key
        return tv.TVMaze().run(tv.Config(**config), ProviderRequest(**payload))

    monkeypatch.setattr(tv, "fetch", fetch)
    monkeypatch.setattr("app.plugins.service.execute", execute)
    preview = ROOT + "/" + uid + "/preview"
    data = c.post(preview, json={"identifier": "A & B"}).json()
    assert data["works"][0]["description"] == "Test & more"
    assert requests == ["/search/shows?q=A+%26+B"]
    assert c.post(preview, json={"identifier": "12"}).status_code == 429
    assert c.get("/api/v1/stats").json()["works"] == 0
    task = "/api/v1/tasks"
    assert c.post(task, json={"source_id": uid, "identifier": "Sample"}).status_code == 422
    assert c.post(task, json={"source_id": uid, "identifier": "12"}).status_code == 202
    with pytest.raises(ValueError):
        execute(key, {}, {"mode": "lookup", "identifier": "13"})
    assert requests[-1] == "/shows/13"
    monkeypatch.setattr(tv, "fetch", lambda url: None)
    assert execute(key, {}, {"mode": "lookup", "identifier": "12"}).works == []
