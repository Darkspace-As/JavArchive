import json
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
    (state / "identity").chmod(0o600)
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
    (state / "admin").chmod(0o600)
    assert node.password() == password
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
        SimpleNamespace(
            Popen=lambda *a, **k: pytest.fail(), SubprocessError=RuntimeError
        ),
    )
    monkeypatch.setattr(
        node, "signal", SimpleNamespace(SIGTERM=15, signal=lambda *args: None)
    )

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
