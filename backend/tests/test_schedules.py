from datetime import timedelta
from uuid import UUID

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.catalog.tables import metadata, source_profiles
from app.database.session import session
from app.main import app
from app.schedules import service as schedules
from app.security.auth import require_admin
from app.tasks import service as tasks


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
            assert c.get("/api/v1/schedules/00000000-0000-0000-0000-000000000000").status_code == 401
            app.dependency_overrides[require_admin] = lambda: "admin"
            assert c.put("/api/v1/plugins/javarchive.synthetic/config",
                         json={"enabled": True}).status_code == 200
            result = c.post("/api/v1/source-profiles", json={
                "name": "Incremental fixture", "plugin_id": "javarchive.synthetic",
                "enabled": True, "authorized": True, "authorization_note": "Fictional fixture",
                "mode": "incremental", "config": {"count": 5, "batch_size": 2},
                "min_interval_seconds": 15,
            })
            assert result.status_code == 201, result.text
            yield c, engine, result.json()["id"]
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def run_one(engine, source_id):
    with Session(engine) as db:
        db.execute(source_profiles.update().where(source_profiles.c.id == UUID(source_id))
                   .values(last_collection_at=tasks.utc()-timedelta(seconds=30)))
        db.commit()
        claim = tasks.claim(db)
        assert claim
        tasks.execute_claim(db, *claim)


def test_schedule_and_cursor(setup):
    c, engine, source_id = setup
    path = "/api/v1/schedules/" + source_id
    assert c.get(path).json()["enabled"] is False
    response = c.put(path, json={"enabled": True, "interval_seconds": 60})
    assert response.status_code == 200, response.text
    future = tasks.utc()+timedelta(seconds=61)
    with Session(engine) as db:
        assert schedules.dispatch_due(db, future) == 1
        assert schedules.dispatch_due(db, future) == 0
        # A further due interval while the first task is pending must not queue again.
        assert schedules.dispatch_due(db, future+timedelta(seconds=61)) == 0
    assert c.get(path).json()["last_status"] == "active_task"
    assert len(c.get("/api/v1/tasks").json()) == 1
    assert c.get("/api/v1/tasks").json()[0]["trigger"] == "scheduled"
    run_one(engine, source_id)
    source_path = "/api/v1/source-profiles/" + source_id
    assert c.get(source_path).json()["sync_cursor"] == "2"
    assert c.get("/api/v1/stats").json()["works"] == 2
    with Session(engine) as db:
        assert schedules.dispatch_due(db, future+timedelta(seconds=122)) == 1
    run_one(engine, source_id)
    assert c.get(source_path).json()["sync_cursor"] == "4"
    assert c.get("/api/v1/stats").json()["works"] == 4
    assert c.put(path, json={"enabled": False, "interval_seconds": 60}).status_code == 200
    with Session(engine) as db:
        assert schedules.dispatch_due(db, future+timedelta(days=7)) == 0


def test_failure_keeps_cursor(setup, monkeypatch):
    c, engine, source_id = setup
    source_path = "/api/v1/source-profiles/" + source_id
    c.post("/api/v1/tasks", json={"source_id": source_id})
    run_one(engine, source_id)
    assert c.get(source_path).json()["sync_cursor"] == "2"

    def fail(*args):
        raise ValueError("fixture failure")

    monkeypatch.setattr("app.plugins.service.execute", fail)
    c.post("/api/v1/tasks", json={"source_id": source_id})
    run_one(engine, source_id)
    assert c.get(source_path).json()["sync_cursor"] == "2"
    assert c.get("/api/v1/stats").json()["works"] == 2
    assert any(t["status"] == "failed" for t in c.get("/api/v1/tasks").json())
