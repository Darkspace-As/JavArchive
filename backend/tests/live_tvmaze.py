"""Opt-in live acceptance. Run only against a fresh, disposable PostgreSQL database."""
import os
import socket
import ssl
import time
from uuid import uuid4

import httpx
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database.session import get_engine
from app.main import app
from app.tasks import service


def main():
    if (os.getenv("JAVARCHIVE_LIVE_TVMAZE") != "1"
            or not os.getenv("POSTGRES_DB", "").endswith("_ci_test")):
        raise SystemExit("Requires explicit permission and disposable test database")
    remote = os.getenv("JAVARCHIVE_COMPOSE_TLS") == "1"
    if remote:
        if (not os.getenv("COMPOSE_PROJECT_NAME", "").startswith("javarchive-ci-")
                or socket.gethostbyname("archive.test") != "127.0.0.1"):
            raise SystemExit("Only an isolated test stack on loopback is supported")
        tls = ssl.create_default_context(cafile=os.path.join(os.environ["PRIVATE_TLS_DIR"], "cert.pem"))
        session = httpx.Client(base_url="https://archive.test:56456/api/v1/", verify=tls,
                               trust_env=False, timeout=25)
    else:
        session = TestClient(app, base_url="http://localhost/api/v1/")
    with session as client:
        def call(method, path, body=None):
            r = client.request(method, path, json=body)
            if r.is_error:
                raise RuntimeError(path.split("?")[0], r.status_code, r.json().get("detail"))
            return r.json() if r.content else None

        call("POST", "auth/login", {"username": "admin", "password": os.environ["ADMIN_PASSWORD"]})
        assert call("GET", "stats")["works"] == 0
        assert not call("GET", "source-profiles") and not call("GET", "tasks")
        call("PUT", "plugins/javarchive.tvmaze/config", {"enabled": True})
        body = dict(name="TVmaze", plugin_id="javarchive.tvmaze", enabled=True, authorized=True,
                    authorization_note="https://www.tvmaze.com/api CC BY-SA", mode="lookup",
                    fields=["source_reference", "release_date"], min_interval_seconds=15)
        source = call("POST", "source-profiles", body)
        path = "source-profiles/" + source["id"]
        results = call("POST", path + "/preview", {"identifier": "Planet Earth"})["works"]
        key = next(x["identifier"] for x in results if x["title"] == "Planet Earth")
        print("Live preview count", len(results), "selected TVmaze ID", key, flush=True)
        assert call("GET", "stats")["works"] == 0

        def collect():
            job = call("POST", "tasks", {"source_id": source["id"], "identifier": key})
            for _ in range(100):
                if not remote:
                    with Session(get_engine()) as db:
                        claim = service.claim(db)
                        if claim:
                            assert str(claim[0]) == job["id"]
                            service.execute_claim(db, *claim)
                state = call("GET", "tasks/" + job["id"])
                if state["status"] in ("failed", "succeeded"):
                    print(state["status"], state["created"], state["updated"], state["skipped"],
                          state.get("error_code"), flush=True)
                    assert state["status"] == "succeeded"
                    return state
                time.sleep(1)
            raise RuntimeError("Timed out waiting for worker")

        assert collect()["created"] == 1
        work, = call("GET", "works")
        assert not work["description"]
        personal = "personal/works/" + work["id"]
        private = call("PUT", personal, dict(favorite=True, rating=8, note="synthetic note"))
        viewing = personal + "/viewings/" + str(uuid4())
        call("PUT", viewing, {"viewed_on": "2025-01-01"})
        body["fields"].append("description")
        call("PUT", path, body)
        assert collect()["updated"] == 1
        assert collect()["skipped"] == 1
        final, = call("GET", "works")
        assert final["id"] == work["id"] and final["description"]
        assert call("GET", personal) == private
        assert call("GET", personal + "/viewings")["count"] == 1
        call("POST", "auth/logout")
        assert client.get("auth/me").status_code == 401
        print("Verified enrichment, deduplication, personal data and logout")


if __name__ == "__main__":
    main()
