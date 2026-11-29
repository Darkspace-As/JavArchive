import pytest
from private_access import settings


@pytest.fixture
def env(tmp_path):
    (tmp_path / "cert.pem").write_text("synthetic fixture")
    key = tmp_path / "key.pem"
    key.write_text("synthetic fixture")
    key.chmod(0o600)
    return {"PRIVATE_TLS_HOST": "archive.example.test", "PRIVATE_TLS_DIR": str(tmp_path)}


@pytest.mark.parametrize("host", ["*.example.test", "foo;bar.test", "127.0.0.1",
                                  "http://example.test", "example..test", "foo_bar.test"])
def test_bad_hosts(env, host):
    with pytest.raises(ValueError):
        settings({**env, "PRIVATE_TLS_HOST": host})


@pytest.mark.parametrize("bind", ["0.0.0.0", "::", "8.8.8.8", "169.254.169.254"])
def test_bad_binds(env, bind):
    with pytest.raises(ValueError):
        settings({**env, "PRIVATE_TLS_BIND": bind})


def test_allowed_settings(env):
    assert settings(env)[:3] == ("archive.example.test", "127.0.0.1", 8443)
    assert settings({**env, "PRIVATE_TLS_BIND": "100.64.1.2"})[1] == "100.64.1.2"
    with pytest.raises(ValueError):
        settings({**env, "PRIVATE_TLS_PORT": "0"})
