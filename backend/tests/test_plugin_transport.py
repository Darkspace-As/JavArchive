import socket
from threading import Thread

import pytest

from app.plugins.daemon import process
from app.plugins.registry import details, discover
from app.plugins.transport import receive, send, remote_execute
from app.sources.http_feed import FEED_ID


def test_offline_protocol(tmp_path):
    path = str(tmp_path / "runner.sock")
    plugin = discover()["javarchive.synthetic"]
    fingerprint = details(plugin)["fingerprint"]
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        server.bind(path)
        server.listen(1)

        def handle():
            conn, _ = server.accept()
            with conn:
                body = receive(conn, 1_050_000)
                send(conn, process(body), 2_100_000)

        thread = Thread(target=handle)
        thread.start()
        try:
            result = remote_execute(path, plugin.manifest.id, {"count": 1}, {}, fingerprint)
            assert len(result.works) == 1
        finally:
            thread.join(timeout=20)
    assert not thread.is_alive()


def test_reject_network_and_mismatched_manifest():
    with pytest.raises(ValueError):
        process({"id": FEED_ID})
    with pytest.raises(ValueError):
        process({"id": "javarchive.synthetic", "fingerprint": "0"*64})


def test_bounded_transport():
    left, right = socket.socketpair()
    with left, right:
        with pytest.raises(ValueError):
            send(left, {"oversized": "x"*100}, 10)
