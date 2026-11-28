"""Run against an isolated Compose CI database, never a personal database."""
import json
import urllib.request

BASE = "http://127.0.0.1:8080/api/v1"


def call(path, data=None):
    body = json.dumps(data).encode() if data is not None else None
    request = urllib.request.Request(BASE + path, data=body,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.load(response)


fixture = {"works": [{"namespace": "test", "identifier": "ci-001",
                     "title": "Synthetic CI fixture"}]}
assert call("/import/json", fixture) == {"created": 1, "skipped": 0}
assert call("/import/json", fixture) == {"created": 0, "skipped": 1}
assert call("/works")[0]["title"] == "Synthetic CI fixture"
assert call("/export/json")["works"][0]["identifier"] == "ci-001"
