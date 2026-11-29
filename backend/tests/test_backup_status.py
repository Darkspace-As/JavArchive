import json

from app.system.backup_status import read_report


def test_status_validation(tmp_path, monkeypatch):
    monkeypatch.delenv("JAVARCHIVE_BACKUP_STATUS", raising=False)
    assert read_report()["state"] == "not_configured"
    path = tmp_path / "status.json"
    assert read_report(path)["state"] == "unavailable"
    data = {"schema": 1, "checked_at": "2026-11-29T00:00:00Z", "outcome": "success",
            "schedule_hours": 24, "count": 3, "verified_count": 2,
            "encrypted_count": 2, "total_bytes": 1000, "latest": None}
    path.write_text(json.dumps(data))
    assert read_report(path)["report"]["count"] == 3
    path.write_text(json.dumps({**data, "secret": "not for browser"}))
    assert read_report(path) == {"state": "invalid", "report": None}
    path.write_text(json.dumps({**data, "encrypted_count": 9}))
    assert read_report(path)["state"] == "invalid"
    path.write_bytes(b"x"*8193)
    assert read_report(path)["state"] == "invalid"
