"""Actual HTTPS/session checks against a disposable loopback CI deployment."""
import os
import subprocess
from pathlib import Path

if (os.getenv("JAVARCHIVE_CI_SMOKE") != "1" or
        not os.getenv("POSTGRES_DB", "").endswith("_ci_test") or
        not os.getenv("COMPOSE_PROJECT_NAME", "").startswith("javarchive-ci-") or
        os.getenv("PRIVATE_TLS_BIND") != "127.0.0.1"):
    raise SystemExit("Private HTTPS smoke requires disposable loopback CI")
host = os.environ["PRIVATE_TLS_HOST"]
port = os.environ["PRIVATE_TLS_PORT"]
base = f"https://{host}:{port}"
cert = str(Path(os.environ["PRIVATE_TLS_DIR"]) / "cert.pem")
common = ["curl", "--silent", "--show-error", "--noproxy", "*", "--max-time", "15",
          "--resolve", f"{host}:{port}:127.0.0.1", "--cacert", cert]


def request(path, *args, status=200):
    result = subprocess.check_output(common + ["--write-out", "\n%{http_code}",
                                     *args, base + path], text=True)
    content, code = result.rsplit("\n", 1)
    assert int(code) == status, (path, code)
    return content


def main():
    import json
    import tempfile
    import time
    for attempt in range(20):
        try:
            request("/api/v1/health")
            break
        except (subprocess.CalledProcessError, AssertionError):
            if attempt == 19:
                raise
            time.sleep(2)
    request("/")
    request("/api/v1/works", status=401)
    request("/api/v1/health", "-H", "Host: invalid.example.test", status=421)
    login = json.dumps({"username": "admin", "password": os.environ["ADMIN_PASSWORD"]})
    args = ("-H", "Content-Type: application/json", "--data-binary", login)
    request("/api/v1/auth/login", *args, "-H", "Origin: https://wrong.example.test", status=403)
    request("/api/v1/auth/login", *args, "-H", f"Origin: http://{host}:{port}", status=403)
    with tempfile.TemporaryDirectory() as temp:
        jar = str(Path(temp) / "cookies")
        headers = str(Path(temp) / "headers")
        request("/api/v1/auth/login", *args, "-H", "Origin: " + base,
                "-c", jar, "-D", headers)
        text = Path(headers).read_text().lower()
        assert "secure" in text and "httponly" in text and "samesite=strict" in text
        assert "strict-transport-security:" in text and "cache-control: no-store" in text
        request("/api/v1/auth/me", "-b", jar)
        request("/api/v1/auth/logout", "-b", jar, "-X", "POST", "-H", "Origin: " + base, status=204)
        request("/api/v1/auth/me", "-b", jar, status=401)
    result = subprocess.run(["curl", "--silent", "--noproxy", "*", "--max-time", "3",
                             "http://127.0.0.1:8080/api/v1/health"], capture_output=True)
    assert result.returncode != 0, "Plain HTTP port still exposed"
    print("Private HTTPS verified: TLS trust, Host rejection, Secure/HttpOnly/SameSite cookie, CSRF, logout, HTTP port closed.")


if __name__ == "__main__":
    main()
