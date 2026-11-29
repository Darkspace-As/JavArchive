from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.main import app

client = TestClient(app, base_url="http://localhost")


def test_ready(monkeypatch):
    monkeypatch.setattr("app.api.health.check_database", lambda: True)
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok", "database": "connected", "version": "1.0.0-rc.6"
    }


def test_database_failure(monkeypatch):
    def fail():
        raise OperationalError(None, None, Exception("private connection details"))

    monkeypatch.setattr("app.api.health.check_database", fail)
    response = client.get("/api/v1/health")
    assert response.status_code == 503
    assert response.json()["database"] == "unavailable"
    assert "private connection details" not in response.text
