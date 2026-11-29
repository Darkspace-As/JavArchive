"""Bounded local Unix-socket protocol for the isolated offline executor."""
import json
import socket
import subprocess

from javarchive_sdk import PluginResult

MAX_REQUEST = 1_050_000
MAX_RESPONSE = 2_100_000


def receive(sock, limit):
    data = bytearray()
    while len(data) <= limit:
        chunk = sock.recv(min(65536, limit + 1 - len(data)))
        if not chunk:
            break
        data.extend(chunk)
    if len(data) > limit:
        raise ValueError("Plugin transport size exceeded")
    return json.loads(data)


def send(sock, body, limit):
    data = json.dumps(body, ensure_ascii=False).encode()
    if len(data) > limit:
        raise ValueError("Plugin transport size exceeded")
    sock.sendall(data)
    sock.shutdown(socket.SHUT_WR)


def remote_execute(path, plugin_id, config, payload, fingerprint):
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
            sock.settimeout(20)
            sock.connect(path)
            send(sock, {"id": plugin_id, "config": config, "payload": payload,
                        "fingerprint": fingerprint}, MAX_REQUEST)
            result = receive(sock, MAX_RESPONSE)
    except TimeoutError as exc:
        raise subprocess.TimeoutExpired("offline plugin", 20) from exc
    if result.get("status") == "timeout":
        raise subprocess.TimeoutExpired("offline plugin", 15)
    if result.get("status") != "ok":
        raise ValueError("Offline plugin failed")
    return PluginResult.model_validate(result["result"])
