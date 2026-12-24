import pytest

import phone_preview as preview


def test_magic_dns_requires_running_private_device():
    assert preview.dns_name({"BackendState": "Running", "Self": {
        "DNSName": "Node.example.ts.net."}}) == "node.example.ts.net"
    for name in ["", "127.0.0.1", "test.invalid", "user@node.a.ts.net", "node.a.ts.net:80"]:
        with pytest.raises(ValueError):
            preview.dns_name({"BackendState": "Running", "Self": {"DNSName": name}})
    with pytest.raises(ValueError):
        preview.dns_name({"BackendState": "Stopped", "Self": {"DNSName": "node.a.ts.net"}})


def test_preview_secret_not_replaced(tmp_path, monkeypatch):
    monkeypatch.setattr(preview, "ENV_FILE", tmp_path / "key")
    monkeypatch.setattr(preview, "run", lambda *a: "previous_volume")
    with pytest.raises(ValueError):
        preview.load_secret()
    assert not preview.ENV_FILE.exists()
    monkeypatch.setattr(preview, "run", lambda *a: "")
    key = preview.load_secret()
    assert len(key) == 64 and key == preview.load_secret()
    assert "ADMIN_PASSWORD" not in preview.ENV_FILE.read_text()


def test_preview_refuses_exposed_port(monkeypatch):
    monkeypatch.setattr(preview, "run", lambda *a, **kw:
                        '{"services":{"api":{"environment":{}}, "web":{"ports":'
                        '[{"host_ip":"0.0.0.0","published":"18088","target":8080}]}}}')
    with pytest.raises(ValueError):
        preview.validate({"PHONE_PREVIEW_HOST": "preview.a.ts.net"})
