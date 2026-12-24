import json
import ssl
from pathlib import Path
from types import SimpleNamespace

import pytest

import phone_node as node


@pytest.fixture
def state(tmp_path, monkeypatch):
    monkeypatch.setattr(node, "STATE", tmp_path)
    monkeypatch.setattr(node.preview, "ENV_FILE", tmp_path / "database")
    return tmp_path


def test_pinned_device_and_account(state):
    status = {
        "BackendState": "Running",
        "Self": {
            "DNSName": "shelf.example.ts.net.",
            "Online": True,
            "ID": "node1",
            "UserID": 12,
        },
    }
    assert node.bind_identity(status) == "shelf.example.ts.net"
    assert (state / "identity").stat().st_mode & 0o077 == 0
    for change in [
        {"ID": "node2"},
        {"UserID": 13},
        {"DNSName": "shelf.other.ts.net."},
        {"Online": False},
    ]:
        with pytest.raises(ValueError):
            node.bind_identity({**status, "Self": {**status["Self"], **change}})
    assert node.bind_identity(status) == "shelf.example.ts.net"


def test_admin_never_in_status(state):
    password = node.password()
    assert len(password) > 20
    assert (state / "admin").stat().st_mode & 0o077 == 0
    assert node.password() == password
    (state / "admin").chmod(0o644)
    with pytest.raises(ValueError, match="Unsafe node file"):
        node.password()
    node.save("ready", "https://shelf.example.ts.net:8443/")
    node.save("offline")
    assert json.loads((state / "stage.json").read_text()) == {
        "stage": "offline",
        "url": "",
    }
    node.preview.ENV_FILE.touch()
    (state / "admin").unlink()
    with pytest.raises(ValueError):
        node.password()


def test_only_own_foreground_loopback_route_is_ready():
    host = "shelf.example.ts.net"
    handlers = {"/": {"Proxy": node.preview.TARGET}}
    route = {
        "TCP": {"8443": {"HTTPS": True}},
        "Web": {host + ":8443": {"Handlers": handlers}},
    }
    config = {"Foreground": {"session": route}}
    assert node.route_ready(config, host)
    assert not node.route_ready({}, host)
    assert not node.route_ready(route, host)
    assert not node.route_ready(config, "other.example.ts.net")
    assert not node.route_ready(
        {**config, "AllowFunnel": {"shelf.example.ts.net:8443": True}}, host
    )
    handlers["/"]["Proxy"] = "http://127.0.0.1:9999"
    assert not node.route_ready(config, host)


def test_never_publish_with_other_serve_config_or_without_consent(state, monkeypatch):
    host = "shelf.example.ts.net"
    status = {
        "BackendState": "Running",
        "Self": {"DNSName": host, "Online": True, "ID": "node1", "UserID": 12},
        "CurrentTailnet": {"MagicDNSEnabled": True},
    }
    calls = []
    monkeypatch.setattr(node, "tail_status", lambda: status)
    monkeypatch.setattr(node, "healthy", lambda _: True)
    monkeypatch.setattr(node, "activate", lambda *args: None)
    monkeypatch.setattr(node.preview, "preflight", lambda: None)
    monkeypatch.setattr(node.preview, "load_secret", lambda: "a" * 64)
    monkeypatch.setattr(node, "serve_config", lambda: {"TCP": {"443": {"HTTPS": True}}})
    monkeypatch.setattr(
        node,
        "subprocess",
        SimpleNamespace(Popen=lambda *a, **k: pytest.fail(), SubprocessError=RuntimeError),
    )
    monkeypatch.setattr(node, "signal", SimpleNamespace(SIGTERM=15, signal=lambda *args: None))

    def progress(_):
        calls.append(json.loads((state / "stage.json").read_text())["stage"])
        if len(calls) == 1:
            status["CertDomains"] = [host]
        else:
            raise SystemExit(0)

    monkeypatch.setattr(node, "time", SimpleNamespace(sleep=progress))
    old = node.os.umask(0o077)
    try:
        with pytest.raises(SystemExit):
            node.main()
    finally:
        node.os.umask(old)
    assert calls == ["https", "route"]
    assert not Path(state / "pid").exists()


def test_tls_pending_retries_and_revokes_stale_ready(state, monkeypatch):
    clock = [0]
    checks = iter([False, False, True, False])
    monkeypatch.setattr(node, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    monkeypatch.setattr(node, "https_health", lambda *_: next(checks))
    probe = node.GatewayCheck()
    for second, expected in [
        (0, "tls"),
        (14, "tls"),
        (15, "tls"),
        (44, "tls"),
        (45, "ready"),
        (164, "ready"),
        (165, "tls"),
    ]:
        clock[0] = second
        probe.update({}, "shelf.example.ts.net")
        actual = json.loads((state / "stage.json").read_text())
        assert actual["stage"] == expected
        assert actual["url"] == (
            "https://shelf.example.ts.net:8443/" if expected == "ready" else ""
        )


def test_failed_cert_never_triggers_http_fallback(monkeypatch):
    stopped = []
    status = {"Self": {"TailscaleIPs": ["100.64.0.1"]}}
    host = "shelf.example.ts.net"

    def fail_handshake(client, server_hostname):
        assert server_hostname == host
        raise ssl.SSLCertVerificationError("untrusted")

    def start(args, **kwargs):
        assert args == ["tailscale", "nc", "100.64.0.1", "8443"]
        return "child"

    monkeypatch.setattr(node.subprocess, "Popen", start)
    monkeypatch.setattr(node, "stop", stopped.append)
    monkeypatch.setattr(
        node.ssl,
        "create_default_context",
        lambda: SimpleNamespace(wrap_socket=fail_handshake),
    )
    assert not node.https_health(status, host)
    assert stopped == ["child"]
    assert not node.https_health({"Self": {}}, host)
