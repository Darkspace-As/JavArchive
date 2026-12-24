import base64
from io import BytesIO

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.catalog.tables import metadata
from app.database.session import session
from app.main import app
from app.security.auth import require_admin


@pytest.fixture
def client():
    engine = sa.create_engine("sqlite://", poolclass=StaticPool,
                              connect_args={"check_same_thread": False})
    metadata.create_all(engine)

    def override():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[session] = override
    try:
        with TestClient(app, base_url="http://localhost") as c:
            assert c.get("/api/v1/search/suggestions?q=ab").status_code == 401
            app.dependency_overrides[require_admin] = lambda: "admin"
            yield c
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def work(c, identifier="fixture-1", title="Synthetic original", **extra):
    r = c.post("/api/v1/works", json={
        "namespace": "fixture", "identifier": identifier, "title": title, **extra})
    assert r.status_code == 201, r.text
    return r.json()


def test_alias_search_and_rank(client):
    c = client
    person = c.post("/api/v1/references/people", json={"name": "Fixture person"}).json()
    studio = c.post("/api/v1/references/studios", json={"name": "Fixture studio"}).json()
    a = work(c, people_ids=[person["id"]], studio_id=studio["id"])
    b = work(c, "fixture-2", "fixture-1")
    root = "/api/v1/enrichment/aliases/"
    for kind, entity_id, name, language in (
        ("works", a["id"], "別名テスト", "ja"),
        ("people", person["id"], "人物别名", "zh-CN"),
        ("studios", studio["id"], "Alternate studio", "en"),
    ):
        body = {"aliases": [{"language": language, "name": name}]}
        assert c.put(root+kind+"/"+entity_id, json=body).status_code == 200
        assert c.get(root+kind+"/"+entity_id).json() == body
        result = c.post("/api/v1/search/works", json={"filters": {"q": name}})
        assert result.status_code == 200, result.text
        assert [w["id"] for w in result.json()["works"]] == [a["id"]]
    assert c.get("/api/v1/references/people?q=人物别名").json()[0]["id"] == person["id"]
    assert c.get("/api/v1/references/studios?q=Alternate").json()[0]["id"] == studio["id"]
    result = c.post("/api/v1/search/works", json={
        "filters": {"q": "fixture-1", "sort": "relevance"}}).json()
    assert [w["id"] for w in result["works"]] == [a["id"], b["id"]]
    assert c.get("/api/v1/search/suggestions?q=別名").json()[0]["id"] == a["id"]
    path = root+"works/"+a["id"]
    duplicate = {"aliases": [{"language": "en", "name": "ABC"},
                              {"language": "en", "name": "ＡＢＣ"}]}
    assert c.put(path, json=duplicate).status_code == 422
    assert c.get(path).json()["aliases"][0]["name"] == "別名テスト"


def test_private_cover(client):
    c = client
    id_ = work(c)["id"]
    path = "/api/v1/enrichment/covers/"+id_
    assert c.get(path).status_code == 404
    out = BytesIO()
    Image.new("RGB", (1200, 100), "blue").save(out, "PNG")
    data = base64.b64encode(out.getvalue()).decode()
    assert c.put(path, json={"data": data, "authorization_note": " "}).status_code == 422
    assert c.put(path, json={"data": "bad", "authorization_note": "Fixture"}).status_code == 422
    # Only PNG/JPEG enter the cover pipeline. Reject even an ordinary TIFF.
    other = BytesIO()
    Image.new("RGB", (5, 5), "blue").save(other, "TIFF")
    rejected = c.put(path, json={"data": base64.b64encode(other.getvalue()).decode(),
                                 "authorization_note": "Synthetic TIFF"})
    assert rejected.status_code == 422
    assert c.get(path).status_code == 404
    result = c.put(path, json={"data": data, "authorization_note": "Synthetic artwork"})
    assert result.status_code == 204, result.text
    info = c.get("/api/v1/enrichment/cover-info/"+id_).json()
    assert info["width"] == 800
    response = c.get(path)
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["cache-control"] == "no-store"
    assert Image.open(BytesIO(response.content)).format == "JPEG"
    assert c.get("/api/v1/enrichment/cover-index?ids="+id_).json() == [id_]
    app.dependency_overrides.pop(require_admin)
    assert c.get(path).status_code == 401
    app.dependency_overrides[require_admin] = lambda: "admin"
    assert c.delete(path).status_code == 204
    assert c.get(path).status_code == 404
