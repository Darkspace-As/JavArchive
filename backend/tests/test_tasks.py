from datetime import timedelta

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.catalog.tables import collection_tasks, metadata
from app.database.session import session
from app.main import app
from app.security.auth import require_admin
from app.tasks import service


@pytest.fixture
def setup():
    engine = sa.create_engine("sqlite://", poolclass=StaticPool,
                              connect_args={"check_same_thread": False})
    metadata.create_all(engine)

    def override():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[session] = override
    try:
        with TestClient(app, base_url="http://localhost") as c:
            assert c.get("/api/v1/tasks").status_code == 401
            app.dependency_overrides[require_admin] = lambda: "admin"
            c.put("/api/v1/plugins/javarchive.synthetic/config", json={"enabled": True})
            source = c.post("/api/v1/source-profiles", json={
                "name": "Worker test", "plugin_id": "javarchive.synthetic",
                "enabled": True, "authorized": True, "authorization_note": "Synthetic fixture",
                "config": {"count": 2}, "min_interval_seconds": 15,
            })
            assert source.status_code == 201, source.text
            yield c, engine, source.json()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_worker_atomic_import_and_duplicate(setup):
    client, engine, source = setup
    body = {"source_id": source["id"]}
    job = client.post("/api/v1/tasks", json=body)
    assert job.status_code == 202, job.text
    path = "/api/v1/tasks/" + job.json()["id"]
    assert client.post("/api/v1/tasks", json=body).status_code == 409
    with Session(engine) as db:
        service.execute_claim(db, *service.claim(db))
    assert client.get(path).json()["created"] == 2
    assert client.get(path).json()["status"] == "succeeded"
    assert client.get("/api/v1/stats").json()["works"] == 2
    second = client.post("/api/v1/tasks", json=body).json()
    with Session(engine) as db:
        service.execute_claim(db, *service.claim(db))
        assert client.get("/api/v1/tasks/" + second["id"]).json()["status"] == "pending"
        from app.catalog.tables import source_profiles
        db.execute(source_profiles.update().values(
            last_collection_at=service.utc()-timedelta(seconds=30)))
        db.execute(collection_tasks.update().where(collection_tasks.c.status == "pending").values(
            available_at=service.utc()-timedelta(seconds=1)))
        db.commit()
        service.execute_claim(db, *service.claim(db))
    assert client.get("/api/v1/tasks/" + second["id"]).json()["skipped"] == 2
    assert client.get("/api/v1/stats").json()["works"] == 2


def test_recovery_fences_old_claim(setup):
    client, engine, source = setup
    job = client.post("/api/v1/tasks", json={"source_id": source["id"]}).json()
    with Session(engine) as db:
        old = service.claim(db)
        new = service.claim(db, service.utc()+timedelta(seconds=61))
        assert old[0] == new[0] and old[1] != new[1]
        service.execute_claim(db, *old)
        service.execute_claim(db, *new)
    result = client.get("/api/v1/tasks/" + job["id"]).json()
    assert result["status"] == "succeeded" and result["attempts"] == 2
    assert result["created"] == 2


def test_failure_no_write(setup, monkeypatch):
    client, engine, source = setup
    job = client.post("/api/v1/tasks", json={"source_id": source["id"]}).json()

    def fail(*args):
        raise ValueError("private data")

    monkeypatch.setattr("app.plugins.service.execute", fail)
    with Session(engine) as db:
        service.execute_claim(db, *service.claim(db))
    result = client.get("/api/v1/tasks/" + job["id"]).json()
    assert result["status"] == "failed" and "private data" not in result["error"]
    assert client.get("/api/v1/stats").json()["works"] == 0


def test_cancel_and_retry(setup):
    client, engine, source = setup
    job = client.post("/api/v1/tasks", json={"source_id": source["id"]}).json()
    path = "/api/v1/tasks/" + job["id"]
    assert client.post(path + "/cancel", json={}).json()["status"] == "cancelled"
    with Session(engine) as db:
        assert service.claim(db) is None
    retry = client.post(path + "/retry", json={})
    assert retry.status_code == 202, retry.text
    assert retry.json()["retry_of"] == job["id"]
    assert client.get(path + "/events").json()[0]["event"] in ("queued", "cancelled")
    assert client.get(path).json()["status"] == "cancelled"


def test_timeout_retry_backoff(setup, monkeypatch):
    from subprocess import TimeoutExpired
    client, engine, source = setup
    job = client.post("/api/v1/tasks", json={"source_id": source["id"]}).json()
    path = "/api/v1/tasks/" + job["id"]

    def timeout(*args):
        raise TimeoutExpired("private command", 15)

    monkeypatch.setattr("app.plugins.service.execute", timeout)
    for attempt in range(1, 4):
        with Session(engine) as db:
            db.execute(collection_tasks.update().values(
                available_at=service.utc()-timedelta(seconds=1),
                last_attempt_at=service.utc()-timedelta(seconds=120)))
            db.commit()
            claimed = service.claim(db)
            assert claimed
            service.execute_claim(db, *claimed)
        result = client.get(path).json()
        assert result["attempts"] == attempt
        assert result["error_code"] == "timeout"
        assert result["status"] == ("pending" if attempt < 3 else "failed")
        assert "private" not in result["error"]
    assert client.get("/api/v1/stats").json()["works"] == 0
    events = client.get(path + "/events").json()
    assert sum(e["event"] == "retry_scheduled" for e in events) == 2


def test_cancel_claimed_fences_worker(setup):
    client, engine, source = setup
    job = client.post("/api/v1/tasks", json={"source_id": source["id"]}).json()
    path = "/api/v1/tasks/" + job["id"]
    with Session(engine) as db:
        claimed = service.claim(db)
        assert claimed
    assert client.post(path + "/cancel", json={}).json()["status"] == "cancelled"
    with Session(engine) as db:
        service.execute_claim(db, *claimed)
    assert client.get(path).json()["status"] == "cancelled"
    assert client.get("/api/v1/stats").json()["works"] == 0
