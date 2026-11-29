"""Private sequential executor; deploy without networking or database credentials."""
import os
import socket
import subprocess
from pathlib import Path

from app.plugins.registry import details, discover
from app.plugins.service import execute_local
from app.plugins.transport import MAX_REQUEST, MAX_RESPONSE, receive, send
from app.sources.http_feed import FEED_ID


def process(body):
    if body["id"] == FEED_ID:
        raise ValueError("Network provider prohibited")
    plugin = discover()[body["id"]]
    info = details(plugin)
    if not info["compatible"] or info["fingerprint"] != body["fingerprint"]:
        raise ValueError("Plugin manifest mismatch")
    result = execute_local(body["id"], body["config"], body["payload"])
    return {"status": "ok", "result": result.model_dump(mode="json")}


def main():
    path = Path("/run/javarchive/offline.sock")
    os.umask(0o077)
    path.unlink(missing_ok=True)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        server.bind(str(path))
        path.chmod(0o600)
        server.listen(4)
        while True:
            client, _ = server.accept()
            with client:
                client.settimeout(5)
                try:
                    result = process(receive(client, MAX_REQUEST))
                except subprocess.TimeoutExpired:
                    result = {"status": "timeout"}
                except Exception:
                    result = {"status": "failed"}
                try:
                    send(client, result, MAX_RESPONSE)
                except (OSError, ValueError):
                    pass


if __name__ == "__main__":
    main()
