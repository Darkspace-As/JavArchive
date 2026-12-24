"""Opt-in integration check after live_tvmaze.py, disposable private TLS Compose only."""
import os
import socket
import ssl
import subprocess
import tempfile
from uuid import uuid4

import httpx

db = os.environ["POSTGRES_DB"]
if (os.getenv("JAVARCHIVE_CI_SMOKE") != "1" or not db.endswith("_ci_test")
        or not os.getenv("COMPOSE_PROJECT_NAME", "").startswith("javarchive-ci-")
        or os.getenv("PRIVATE_TLS_BIND") != "127.0.0.1" or os.getenv("PRIVATE_TLS_HOST") != "archive.test"
        or socket.gethostbyname("archive.test") != "127.0.0.1"):
    raise SystemExit("Requires an isolated archive.test loopback stack")

compose = ["docker", "compose", "-f", "compose.yaml", "-f", "compose.private-https.yaml"]
client = httpx.Client(base_url="https://archive.test:56456/api/v1/", trust_env=False, timeout=15,
                      verify=ssl.create_default_context(cafile=os.environ["PRIVATE_TLS_DIR"] + "/cert.pem"))
login = {"username": "admin", "password": os.environ["ADMIN_PASSWORD"]}
origin = {"Origin": "https://archive.test:56456"}


def database(*args, **kwargs):
    return subprocess.run(compose + ["exec", "-T", "db", *args], check=True, **kwargs)


def sql(target, query):
    return database("psql", "-v", "ON_ERROR_STOP=1", "-U", "javarchive", "-d", target, "-Atq",
                    input=query.encode(), stdout=subprocess.PIPE).stdout


def snapshot(target):
    return sql(target, """
    SELECT row_to_json(w) FROM works w ORDER BY id;
    SELECT row_to_json(r) FROM personal_records r ORDER BY work_id;
    SELECT row_to_json(v) FROM personal_viewings v ORDER BY id;
    SELECT version_num FROM alembic_version;
    """)


def check():
    assert client.get("https://archive.test:56456/").status_code == 200
    assert client.get("health", headers={"Host": "invalid.test"}).status_code == 421
    assert client.post("auth/login", json=login, headers={"Origin": "https://other.test"}).status_code == 403
    before = set(sql(db, "SELECT token_hash FROM admin_sessions").splitlines())
    response = client.post("auth/login", json=login, headers=origin)
    assert response.status_code == 200
    assert all(k in response.headers["set-cookie"].lower() for k in ("secure", "httponly", "samesite=strict"))
    status = client.get("system/status").raise_for_status().json()
    assert status["secure_cookie"] and status["private_hosts_configured"]
    for service in ("worker", "scheduler"):
        assert status["services"][service]["status"] == "recent"
    assert status["plugin_boundary"] == "offline_container_and_trusted_online_process"
    work, = client.get("works").raise_for_status().json()
    assert work["namespace"] == "tvmaze" and work["description"]
    path = "personal/works/" + work["id"]
    record = client.get(path).raise_for_status().json()
    assert record["rating"] == 8 and record["favorite"] and record["note"] == "synthetic note"
    assert client.get(path + "/viewings").json()["count"] >= 1
    after = set(sql(db, "SELECT token_hash FROM admin_sessions").splitlines())
    new_session, = after - before
    assert len(new_session) == 64 and bytes.fromhex(new_session.decode())
    sql(db, "UPDATE admin_sessions SET expires_at=now()-interval '1 minute' "
        f"WHERE token_hash='{new_session.decode()}'")
    assert client.get("auth/me").status_code == 401
    client.cookies.clear()
    print("Verified HTTPS, cookie flags, Host, Origin, metadata, private fields and expired session")


if __name__ == "__main__":
    assert sql(db, "SELECT current_database()").decode().strip() == db
    check()
    original = snapshot(db)
    target = "restore_" + uuid4().hex[:16] + "_ci_test"
    with tempfile.TemporaryFile() as backup:
        database("pg_dump", "-Fc", "-U", "javarchive", db, stdout=backup)
        backup.seek(0)
        database("createdb", "-U", "javarchive", "-T", "template0", target)
        database("pg_restore", "-U", "javarchive", "--exit-on-error", "-d", target, stdin=backup)
    assert snapshot(target) == original
    print("Matched restored works, personal records, viewings and schema in", target, flush=True)
    subprocess.run(compose + ["stop"], check=True)
    subprocess.run(compose + ["up", "-d", "--no-build", "--wait", "--wait-timeout", "180"], check=True)
    assert snapshot(db) == original
    check()
    print("Matched complete snapshots after service restart")
