"""Local-only Compose test project and optional foreground Tailscale Serve."""
import argparse
import getpass
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "javarchive-phone-preview"
ENV_FILE = ROOT / ".env.phone-preview"
COMPOSE = ["docker", "compose", "--project-name", PROJECT,
           "-f", "compose.yaml", "-f", "compose.phone-preview.yaml"]
TARGET = "http://127.0.0.1:18088"


def run(*cmd, env=None):
    return subprocess.check_output(cmd, cwd=ROOT, text=True, encoding="utf-8",
                                   stderr=subprocess.PIPE, timeout=20, env=env).strip()


def dns_name(status):
    host = status.get("Self", {}).get("DNSName", "").removesuffix(".").lower()
    if status.get("BackendState") != "Running" or not re.fullmatch(
            r"[a-z0-9][a-z0-9-]*[a-z0-9]?(?:\.[a-z0-9-]+)+\.ts\.net", host):
        raise ValueError("Tailscale is not connected or MagicDNS is unavailable.")
    return host


def preflight():
    endpoint = os.environ.get("DOCKER_HOST") or run(
        "docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    if not endpoint.startswith(("npipe:////./pipe/", "unix:///")):
        raise ValueError("Select a local Docker engine.")
    if run("docker", "info", "--format", "{{.OSType}}") != "linux":
        raise ValueError("Docker must be running in Linux container mode.")


def phone_env(host, admin, database_password):
    if not re.fullmatch(r"[0-9a-f]{64}", database_password):
        raise ValueError("Existing preview database secret is invalid. Restore the original file.")
    if not 16 <= len(admin) <= 512 or not admin.strip() or admin.startswith("replace_with_"):
        raise ValueError("Use a unique test passphrase of 16 to 512 characters.")
    return dict(os.environ, PHONE_PREVIEW_HOST=host, ADMIN_USERNAME="admin",
                ADMIN_PASSWORD=admin, POSTGRES_USER="javarchive", POSTGRES_DB="phone_preview",
                POSTGRES_PASSWORD=database_password, JAVARCHIVE_HTTP_FEEDS="",
                TRUSTED_PLUGIN_DISTRIBUTIONS="")


def load_secret():
    if ENV_FILE.is_symlink():
        raise ValueError("Preview configuration must be a regular file.")
    if not ENV_FILE.exists():
        volumes = run("docker", "volume", "ls", "-q", "--filter",
                      "label=com.docker.compose.project=" + PROJECT)
        if volumes:
            raise ValueError("Found previous volumes. Locate the original preview secret before proceeding.")
        fd = os.open(ENV_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as file:
            file.write("PREVIEW_DATABASE_PASSWORD=" + secrets.token_hex(32) + "\n")
    return ENV_FILE.read_text(encoding="ascii").strip().removeprefix("PREVIEW_DATABASE_PASSWORD=")


def validate(env):
    config = json.loads(run(*COMPOSE, "config", "--format", "json", env=env))
    services = config["services"]
    published = [(name, port.get("host_ip"), str(port["published"]), port["target"])
                 for name, svc in services.items() for port in svc.get("ports", [])]
    api = services["api"]["environment"]
    if (published != [("web", "127.0.0.1", "18088", 8080)]
            or api.get("APP_SECURE_COOKIE") != "true"
            or api.get("APP_PRIVATE_HOSTS") != env["PHONE_PREVIEW_HOST"]):
        raise ValueError("Unexpected port or cookie configuration. Refusing to start.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["config", "check", "start", "stop"])
    args = parser.parse_args()
    dummy = phone_env("preview.invalid.ts.net", secrets.token_hex(24), secrets.token_hex(32))
    if args.action == "config":
        validate(dummy)
        print("Compose file valid. No runtime, account or network check performed.")
        return
    preflight()
    if args.action == "stop":
        subprocess.run([*COMPOSE, "stop"], check=True, cwd=ROOT, env=dummy)
        return
    host = dns_name(json.loads(run("tailscale", "status", "--json")))
    status = json.loads(run("tailscale", "serve", "status", "--json") or "{}") or {}
    if any(status.get(key) for key in ("TCP", "Web", "AllowFunnel", "Services", "Foreground")):
        raise ValueError("Existing Serve/Funnel configuration found. Use a dedicated private node.")
    dummy["PHONE_PREVIEW_HOST"] = host
    validate(dummy)
    print("Private preview URL: https://" + host + ":8443")
    if args.action == "check":
        print("Local preflight passed. Verify tailnet access policy and HTTPS permissions separately.")
        return
    if not sys.stdin.isatty():
        raise ValueError("Start in an interactive terminal.")
    secret = getpass.getpass("Choose the preview admin passphrase (16+ characters): ")
    if getpass.getpass("Confirm passphrase: ") != secret:
        raise ValueError("Passphrases do not match.")
    env = phone_env(host, secret, load_secret())
    subprocess.run([*COMPOSE, "up", "--build", "-d", "--wait", "--wait-timeout", "180"],
                   cwd=ROOT, env=env, check=True)
    print("Keep this terminal open. Ctrl+C ends Serve. Run stop separately to stop the test stack.")
    subprocess.run(["tailscale", "serve", "--https=8443", TARGET], check=True)


if __name__ == "__main__":
    try:
        main()
    except (subprocess.SubprocessError, OSError, json.JSONDecodeError):
        raise SystemExit("Check Docker Engine, Compose 2.24.4+, Tailscale login and local permissions.") from None
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    except KeyboardInterrupt:
        raise SystemExit(130) from None
