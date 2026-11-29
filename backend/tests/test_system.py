from datetime import timedelta

import pytest
import sqlalchemy as sa
from sqlalchemy.orm import Session

from app.catalog.tables import metadata
from app.security.policy import load_policy
from app.system.monitor import pulse, statuses, utc


def test_policy_requires_exact_secure_hosts(monkeypatch):
    monkeypatch.setenv("APP_PRIVATE_HOSTS", "private.example.test")
    monkeypatch.setenv("APP_SECURE_COOKIE", "false")
    with pytest.raises(RuntimeError):
        load_policy()
    monkeypatch.setenv("APP_SECURE_COOKIE", "true")
    assert "private.example.test" in load_policy().hosts
    monkeypatch.setenv("APP_PRIVATE_HOSTS", "*.example.test")
    with pytest.raises(RuntimeError):
        load_policy()


def test_heartbeat():
    engine = sa.create_engine("sqlite://")
    metadata.create_all(engine)
    with Session(engine) as db:
        assert statuses(db)["worker"]["status"] == "unknown"
        pulse(db, "worker")
        pulse(db, "worker")
        assert statuses(db)["worker"]["status"] == "recent"
        assert statuses(db, utc()+timedelta(seconds=100))["worker"]["status"] == "stale"
    engine.dispose()
