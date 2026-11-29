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
            assert c.get("/api/v1/merge-conflicts").status_code == 401
            app.dependency_overrides[require_admin] = lambda: "admin"
            assert c.put("/api/v1/plugins/javarchive.synthetic/config",
                         json={"enabled": True}).status_code == 200
            yield c, engine
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def profile(c, name, priority=50, policy="fill_only", **config):
    response = c.post("/api/v1/source-profiles", json={
        "name": name, "plugin_id": "javarchive.synthetic", "enabled": True,
        "authorized": True, "authorization_note": "Fictional fixture",
        "fields": ["description", "release_date"], "min_interval_seconds": 15,
        "priority": priority, "merge_policy": policy,
        "config": {"count": 1, **config},
    })
    assert response.status_code == 201, response.text
    return response.json()["id"]


def run(c, engine, source_id):
    with Session(engine) as db:
        db.execute(source_profiles.update().where(source_profiles.c.id == UUID(source_id))
                   .values(last_collection_at=tasks.utc()-timedelta(seconds=30)))
        db.commit()
    response = c.post("/api/v1/tasks", json={"source_id": source_id})
    assert response.status_code == 202, response.text
    with Session(engine) as db:
        claim = tasks.claim(db)
        assert claim
        tasks.execute_claim(db, *claim)
    result = c.get("/api/v1/tasks/" + response.json()["id"]).json()
    assert result["status"] == "succeeded", result
    return result


def test_merge_fill_priority_and_review(setup):
    c, engine = setup
    a = profile(c, "A", title_prefix="A")
    b = profile(c, "B", priority=80, policy="priority", title_prefix="B",
                fixture_description="Description B", fixture_release_date="2020-01-02")
    assert run(c, engine, a)["created"] == 1
    result = run(c, engine, b)
    assert result["updated"] == 1 and result["conflicts"] == 0
    w = c.get("/api/v1/works").json()[0]
    assert w["title"] == "B 1" and w["release_date"] == "2020-01-02"
    assert w["description"] == "Description B"
    path = "/api/v1/works/" + w["id"]
    states = {x["field"]: x for x in c.get(path + "/provenance").json()}
    assert states["title"]["source_profile_id"] == b
    body = {key: value for key, value in w.items()
            if key not in {"id", "archived", "created_at", "updated_at"}}
    body["title"] = "My title"
    assert c.put(path, json=body).status_code == 200
    result = run(c, engine, b)
    assert result["conflicts"] == 1 and result["updated"] == 0
    assert run(c, engine, b)["conflicts"] == 0
    conflict = c.get("/api/v1/merge-conflicts").json()[0]
    assert conflict["reason"] == "locked"
    assert c.get(path).json()["title"] == "My title"
    assert c.post("/api/v1/merge-conflicts/" + conflict["id"] + "/resolve",
                  json={"decision": "accept"}).status_code == 200
    assert c.get(path).json()["title"] == "B 1"
    states = {x["field"]: x for x in c.get(path + "/provenance").json()}
    assert states["title"]["locked"] and states["title"]["origin"] == "review"


def test_stale_reject_and_fill_only(setup):
    c, engine = setup
    a = profile(c, "A", title_prefix="A")
    b = profile(c, "B", title_prefix="B", fixture_description="Filled")
    run(c, engine, a)
    result = run(c, engine, b)
    assert result["updated"] == 1 and result["conflicts"] == 1
    w = c.get("/api/v1/works").json()[0]
    assert w["title"] == "A 1" and w["description"] == "Filled"
    conflict = c.get("/api/v1/merge-conflicts").json()[0]
    path = "/api/v1/works/" + w["id"]
    assert c.put(path + "/provenance/title", json={"locked": True}).status_code == 200
    url = "/api/v1/merge-conflicts/" + conflict["id"] + "/resolve"
    assert c.post(url, json={"decision": "accept"}).status_code == 409
    assert c.post(url, json={"decision": "reject"}).status_code == 200
    assert c.get(path).json()["title"] == "A 1"
    assert c.get("/api/v1/merge-conflicts?status=rejected").json()[0]["id"] == conflict["id"]


def test_manual_clear_and_legacy_protection(setup):
    c, engine = setup
    a = profile(c, "A", title_prefix="A", fixture_description="Incoming")
    w = c.post("/api/v1/works", json={"namespace": "synthetic", "identifier": "demo-001",
               "title": "Manual title", "description": "Manual description"}).json()
    path = "/api/v1/works/" + w["id"]
    assert c.put(path, json={"namespace": "synthetic", "identifier": "demo-001",
                 "title": "Manual title", "description": None}).status_code == 200
    result = run(c, engine, a)
    assert result["conflicts"] == 2
    assert c.get(path).json()["description"] is None
    assert c.put(path + "/provenance/description", json={"locked": False}).status_code == 200
    assert run(c, engine, a)["updated"] == 1
    assert c.get(path).json()["description"] == "Incoming"


def test_identity_change_invalidates_review(setup):
    c, engine = setup
    a = profile(c, "A", title_prefix="A")
    b = profile(c, "B", title_prefix="B")
    run(c, engine, a)
    run(c, engine, b)
    conflict = c.get("/api/v1/merge-conflicts").json()[0]
    w = c.get("/api/v1/works").json()[0]
    body = {key: value for key, value in w.items()
            if key not in {"id", "archived", "created_at", "updated_at"}}
    body["identifier"] = "renamed-001"
    assert c.put("/api/v1/works/" + w["id"], json=body).status_code == 200
    assert c.post("/api/v1/merge-conflicts/" + conflict["id"] + "/resolve",
                  json={"decision": "accept"}).status_code == 409


def test_quality_and_bulk_review(setup):
    c, engine = setup
    a = profile(c, "A", title_prefix="A")
    b = profile(c, "B", title_prefix="B", fixture_description="Filled")
    run(c, engine, a)
    run(c, engine, b)
    assert c.post("/api/v1/works", json={"namespace": "other", "identifier": "demo-001",
                 "title": "Different namespace"}).status_code == 201
    summary = c.get("/api/v1/quality/summary").json()
    assert summary["works"] == 2
    assert summary["duplicate_candidate_groups"] == 1
    assert summary["missing"]["description"] == 1
    assert len(c.get("/api/v1/quality/missing?field=description").json()) == 1
    assert c.get("/api/v1/quality/duplicates").json()[0]["count"] == 2
    assert all(s["success_rate"] == 1 for s in c.get("/api/v1/quality/collection").json())
    conflict = c.get("/api/v1/merge-conflicts", params={"field": "title", "source_id": b}).json()[0]
    result = c.post("/api/v1/merge-conflicts/bulk-resolve", json={
        "ids": [conflict["id"], "00000000-0000-0000-0000-000000000000"],
        "decision": "reject"}).json()
    assert [r["ok"] for r in result["results"]] == [True, False]
    assert c.get("/api/v1/quality/summary").json()["pending_conflicts"] == 0


def test_provider_merge_preserves_personal_data(setup):
    c, engine = setup
    a = profile(c, "A", title_prefix="A")
    b = profile(c, "B", priority=80, policy="priority", title_prefix="B",
                fixture_description="Filled")
    run(c, engine, a)
    w = c.get("/api/v1/works").json()[0]
    path = "/api/v1/personal/works/" + w["id"]
    saved = c.put(path, json={"favorite": True, "rating": 8, "note": "Synthetic note",
                              "watch_status": "watched", "personal_tags": ["fixture"]})
    assert saved.status_code == 200, saved.text
    assert run(c, engine, b)["updated"] == 1
    assert c.get("/api/v1/works/" + w["id"]).json()["title"] == "B 1"
    assert c.get(path).json() == saved.json()
