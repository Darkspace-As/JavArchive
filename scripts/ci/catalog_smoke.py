"""Run against an isolated Compose CI database, never a personal database."""
import json
import os
import http.cookiejar
import urllib.request

BASE = "http://127.0.0.1:8080/api/v1"
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def call(path, data=None):
    body = json.dumps(data).encode() if data is not None else None
    request = urllib.request.Request(BASE + path, data=body,
                                     headers={"Content-Type": "application/json"})
    with opener.open(request, timeout=25) as response:
        return json.load(response)


assert call('/auth/login', {'username': 'admin', 'password': os.environ['ADMIN_PASSWORD']})['username'] == 'admin'
assert call('/auth/me')['username'] == 'admin'
fixture = {"works": [{"namespace": "test", "identifier": "ci-001",
                     "title": "Synthetic CI fixture"}]}
assert call("/import/json", fixture) == {"created": 1, "skipped": 0}
assert call("/import/json", fixture) == {"created": 0, "skipped": 1}
assert call("/works")[0]["title"] == "Synthetic CI fixture"
assert call("/export/json")["works"][0]["identifier"] == "ci-001"

assert call('/stats')['works'] == 1
assert call('/works?q=ci-001')[0]['identifier'] == 'ci-001'

plugins = call('/plugins')
assert any(p['manifest']['id'] == 'javarchive.synthetic' for p in plugins)
def configure_plugin():
    req = urllib.request.Request(BASE + '/plugins/javarchive.synthetic/config',
        data=json.dumps({'enabled': True, 'config': {'count': 2}}).encode(),
        method='PUT', headers={'Content-Type': 'application/json'})
    with opener.open(req, timeout=25) as response:
        return json.load(response)
assert configure_plugin()['enabled']
assert call('/plugins/javarchive.synthetic/run', {'mode': 'preview'})['produced'] == 2
assert call('/stats')['works'] == 1
assert call('/plugins/javarchive.synthetic/run', {'mode': 'import'})['created'] == 2
assert call('/plugins/javarchive.synthetic/run', {'mode': 'import'})['skipped'] == 2
assert call('/stats')['works'] == 3

profiles = call('/source-profiles/providers')
assert any(p['manifest']['id'] == 'javarchive.synthetic' for p in profiles)
source = call('/source-profiles', {
    'name': 'CI synthetic profile', 'plugin_id': 'javarchive.synthetic',
    'enabled': True, 'authorized': True, 'authorization_note': 'Synthetic test',
    'mode': 'lookup', 'config': {'count': 2}, 'fields': ['source_reference']
})
preview = call('/source-profiles/' + source['id'] + '/preview', {'identifier': 'demo-002'})
assert preview['produced'] == 1
assert preview['works'][0]['identifier'] == 'demo-002'
assert call('/stats')['works'] == 3

import time
source2 = call('/source-profiles', {
    'name': 'CI worker profile', 'plugin_id': 'javarchive.synthetic',
    'enabled': True, 'authorized': True, 'authorization_note': 'Synthetic test',
    'mode': 'full', 'config': {'count': 2, 'prefix': 'worker-ci'},
    'fields': ['source_reference']
})
job = call('/tasks', {'source_id': source2['id']})
for _ in range(40):
    state = call('/tasks/' + job['id'])
    if state['status'] in ('succeeded', 'failed'):
        break
    time.sleep(1)
assert state['status'] == 'succeeded', state
assert state['created'] == 2
assert call('/stats')['works'] == 5
