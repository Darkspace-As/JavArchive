"""Persistent private preview in a dedicated Linux instance with preloaded images."""
import http.client
import ipaddress
import json
import os
import secrets
import signal
import socket
import ssl
import subprocess
import time
import urllib.request
from pathlib import Path

import phone_preview as preview

STATE = Path("/var/lib/private-preview")
PENDING = "preview.invalid.ts.net"
PROXY = ["tailscale", "serve", "--https=8443", preview.TARGET]


def private_file(name, generate):
    path = STATE / name
    if not path.exists():
        value = generate()
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as file:
            file.write(value + "\n")
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise ValueError("Unsafe node file")
    return path.read_text(encoding="ascii").strip()


def password():
    def create():
        if preview.ENV_FILE.exists():
            raise ValueError("Restore the original administrator password")
        alphabet = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        return "-".join("".join(secrets.choice(alphabet) for _ in range(5)) for _ in range(4))

    return private_file("admin", create)


def bind_identity(status):
    host = preview.dns_name(status)
    node = status["Self"]
    uid = node.get("UserID")
    if not node.get("ID") or not uid or not node.get("Online"):
        raise ValueError("Device not online")
    identity = json.dumps([node["ID"], uid, host])
    if private_file("identity", lambda: identity) != identity:
        raise ValueError("Node, account or hostname changed")
    return host


def route_ready(routes, host):
    if any(routes.get(key) for key in ("AllowFunnel", "Services", "TCP", "Web")):
        return False
    foreground = list((routes.get("Foreground") or {}).values())
    if len(foreground) != 1:
        return False
    route = foreground[0]
    web = route.get("Web") or {}
    key = host + ":8443"
    return (not route.get("AllowFunnel") and set(web) == {key}
            and set(route.get("TCP", {})) == {"8443"}
            and route["TCP"]["8443"].get("HTTPS") is True
            and web[key].get("Handlers") == {"/": {"Proxy": preview.TARGET}})


def save(stage, url=""):
    tmp = STATE / "stage.tmp"
    tmp.write_text(json.dumps({"stage": stage, "url": url}), encoding="ascii")
    tmp.replace(STATE / "stage.json")


def activate(host, admin, database):
    env = preview.phone_env(host, admin, database)
    preview.validate(env)
    # Force nginx to resolve the new API container after a hostname change.
    subprocess.run([*preview.COMPOSE, "up", "-d", "--no-build", "--pull", "never",
                    "--wait", "--wait-timeout", "180"], check=True, cwd=preview.ROOT,
                   env=env, timeout=240)
    subprocess.run([*preview.COMPOSE, "exec", "-T", "web", "nginx", "-s", "reload"],
                   check=True, cwd=preview.ROOT, env=env, timeout=20)


def healthy(host):
    check = urllib.request.Request(preview.TARGET + "/api/v1/health", headers={"Host": host + ":8443"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(check, timeout=4) as reply:
            return reply.status == 200 and reply.url == check.full_url and json.load(reply).get("status") == "ok"
    except (OSError, ValueError):
        return False


def serve_config():
    return json.loads(preview.run("tailscale", "serve", "status", "--json") or "{}") or {}


def tail_status():
    result = subprocess.run(["tailscale", "status", "--json"], capture_output=True, timeout=12)
    return json.loads(result.stdout)


def https_health(status, host):
    """Perform a real handshake through the local userspace Tailscale endpoint."""
    addresses = status["Self"].get("TailscaleIPs") or []
    if not addresses:
        return False
    try:
        address = str(ipaddress.ip_address(addresses[0]))
        client, relay = socket.socketpair()
        with client, relay:
            client.settimeout(12)
            process = subprocess.Popen(
                ["tailscale", "nc", address, "8443"], stdin=relay, stdout=relay,
                stderr=subprocess.DEVNULL,
            )
            try:
                relay.close()
                context = ssl.create_default_context()
                with context.wrap_socket(client, server_hostname=host) as channel:
                    channel.sendall((
                        f"GET /api/v1/health HTTP/1.1\r\nHost: {host}:8443\r\n"
                        "Connection: close\r\n\r\n"
                    ).encode("ascii"))
                    with http.client.HTTPResponse(channel) as response:
                        response.begin()
                        if response.status != 200:
                            return False
                        health = json.loads(response.read(4096))
                        return (isinstance(health, dict) and health.get("status") == "ok"
                                and health.get("database") == "connected")
            finally:
                stop(process)
    except (OSError, ValueError, http.client.HTTPException, subprocess.SubprocessError):
        return False


class GatewayCheck:
    """Keep the foreground proxy alive while certificate issuance is pending."""

    def __init__(self):
        self.next_check = 0.0
        self.verified = False
        self.delay = 15

    def update(self, status, host):
        if time.monotonic() >= self.next_check:
            self.verified = https_health(status, host)
            self.next_check = time.monotonic() + (120 if self.verified else self.delay)
            self.delay = 15 if self.verified else min(self.delay * 2, 300)
        if self.verified:
            save("ready", "https://" + host + ":8443/")
        else:
            save("tls")


def stop(child):
    if child is not None and child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=6)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


def main():
    os.umask(0o077)
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    if STATE.is_symlink() or STATE.stat().st_mode & 0o077 or STATE.stat().st_uid != os.getuid():
        raise ValueError("Use a private state directory")
    preview.ENV_FILE = STATE / "database"
    (STATE / "pid").write_text(str(os.getpid()), encoding="ascii")
    signal.signal(signal.SIGTERM, lambda *_: exit_cleanly())
    gateway = None
    check = GatewayCheck()
    try:
        save("starting")
        preview.preflight()
        admin = password()
        database = preview.load_secret()
        host = PENDING
        if (STATE / "identity").exists():
            host = json.loads(private_file("identity", lambda: ""))[2]
        activate(host, admin, database)
        while True:
            try:
                status = tail_status()
                state = status.get("BackendState")
                if not healthy(host):
                    stage = "backend"
                elif state == "NeedsLogin":
                    stage = "login"
                elif state == "NeedsMachineAuth":
                    stage = "approve"
                elif state != "Running" or not status["Self"].get("Online"):
                    stage = "offline"
                else:
                    stage = "identity"
                    real = bind_identity(status)
                    if real != host:
                        save("starting")
                        activate(real, admin, database)
                        host = real
                        continue
                    if not (status.get("CurrentTailnet") or {}).get("MagicDNSEnabled"):
                        stage = "dns"
                    elif host not in (status.get("CertDomains") or []):
                        stage = "https"
                    elif gateway is not None and gateway.poll() is None:
                        if route_ready(serve_config(), host):
                            check.update(status, host)
                            time.sleep(6)
                            continue
                        stage = "route"
                    elif any(serve_config().values()):
                        stage = "route"
                    else:
                        save("publishing")
                        check = GatewayCheck()
                        gateway = subprocess.Popen(PROXY, stdin=subprocess.DEVNULL,
                                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        time.sleep(4)
                        continue
            except ValueError:
                stage = "identity"
            except (KeyError, OSError, subprocess.SubprocessError):
                stage = "backend"
            stop(gateway)
            gateway = None
            save(stage)
            time.sleep(5)
    finally:
        stop(gateway)
        save("stopped")
        (STATE / "pid").unlink(missing_ok=True)


def exit_cleanly():
    raise SystemExit(0)


if __name__ == "__main__":
    main()
