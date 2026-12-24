"""Run against an isolated Compose CI database, never a personal database."""
import json
import os
import http.cookiejar
import urllib.request

if os.getenv('JAVARCHIVE_CI_SMOKE') != '1' or not os.getenv('POSTGRES_DB', '').endswith('_ci_test'):
    raise SystemExit('Refusing to run outside the explicitly configured disposable CI database')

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

source3 = call('/source-profiles', {
    'name': 'CI incremental profile', 'plugin_id': 'javarchive.synthetic',
    'enabled': True, 'authorized': True, 'authorization_note': 'Synthetic test',
    'mode': 'incremental', 'config': {'count': 4, 'batch_size': 2, 'prefix': 'incremental-ci'},
    'min_interval_seconds': 15
})
schedule_path = '/schedules/' + source3['id']
assert call(schedule_path)['enabled'] is False
def save_schedule(enabled):
    req = urllib.request.Request(BASE + schedule_path,
        data=json.dumps({'enabled': enabled, 'interval_seconds': 60}).encode(),
        method='PUT', headers={'Content-Type': 'application/json'})
    with opener.open(req, timeout=25) as response:
        return json.load(response)
assert save_schedule(True)['enabled']
for _ in range(95):
    profile = call('/source-profiles/' + source3['id'])
    if profile['sync_cursor'] == '2':
        break
    time.sleep(1)
assert profile['sync_cursor'] == '2', profile
assert call(schedule_path)['last_status'] == 'queued'
assert save_schedule(False)['enabled'] is False
assert call('/stats')['works'] == 7
job = call('/tasks', {'source_id': source3['id']})
for _ in range(45):
    state = call('/tasks/' + job['id'])
    if state['status'] in ('succeeded', 'failed'):
        break
    time.sleep(1)
assert state['status'] == 'succeeded', state
assert call('/source-profiles/' + source3['id'])['sync_cursor'] == '4'
assert call('/stats')['works'] == 9

merge_source = call('/source-profiles', {
    'name': 'CI merge profile', 'plugin_id': 'javarchive.synthetic',
    'enabled': True, 'authorized': True, 'authorization_note': 'Synthetic test',
    'config': {'count': 2, 'prefix': 'worker-ci', 'title_prefix': 'Alternative',
               'fixture_description': 'CI metadata supplement'},
    'fields': ['description']
})
job = call('/tasks', {'source_id': merge_source['id']})
for _ in range(40):
    state = call('/tasks/' + job['id'])
    if state['status'] in ('succeeded', 'failed'):
        break
    time.sleep(1)
assert state['status'] == 'succeeded', state
assert state['updated'] == 2 and state['conflicts'] == 2
assert call('/stats')['works'] == 9
assert len(call('/merge-conflicts')) == 2
w = call('/works?q=worker-ci-001')[0]
assert w['description'] == 'CI metadata supplement'
assert any(p['field'] == 'description' and p['source_profile_id'] == merge_source['id']
           for p in call('/works/' + w['id'] + '/provenance'))

assert call('/quality/summary')['pending_conflicts'] == 2
assert call('/quality/summary')['works'] == 9
assert any(e['event'] == 'succeeded' for e in call('/tasks/' + job['id'] + '/events'))
conflicts = call('/merge-conflicts')
review = call('/merge-conflicts/bulk-resolve', {'ids': [c['id'] for c in conflicts], 'decision': 'reject'})
assert all(r['ok'] for r in review['results'])
assert call('/quality/summary')['pending_conflicts'] == 0

search_result = call('/search/works', {'filters': {'namespace': 'synthetic', 'q': 'worker-ci-001'}})
assert search_result['total'] == 1
assert search_result['works'][0]['identifier'] == 'worker-ci-001'
assert call('/search/works', {'filters': {'q': 'CI metadata supplement', 'mode': 'fulltext'}})['total'] == 2
assert call('/search/calendar?start=2020-01-01&end=2020-01-31') == []

work_id = search_result['works'][0]['id']
personal_path = '/personal/works/' + work_id
initial = call(personal_path)
assert initial['revision'] is None

def put_personal(path, data):
    req = urllib.request.Request(BASE + path, data=json.dumps(data).encode(),
                                method='PUT', headers={'Content-Type': 'application/json'})
    with opener.open(req, timeout=25) as response:
        return json.load(response)

record = put_personal(personal_path, {'favorite': True, 'rating': 8, 'watch_status': 'watched',
    'note': 'Synthetic personal note', 'personal_tags': ['fixture'], 'revision': initial['revision']})
assert record['favorite'] and record['rating'] == 8
viewing = put_personal(personal_path + '/viewings/00000000-0000-4000-8000-000000000014',
                       {'viewed_on': '2026-01-01'})
assert viewing['viewed_on'] == '2026-01-01'
assert call(personal_path + '/viewings')['count'] == 1
folder = call('/personal/collections', {'name': 'CI collection'})
assert put_personal('/personal/collections/' + folder['id'] + '/items/' + work_id,
                    {'enabled': True})['enabled']
assert call('/personal/summary')['favorites'] == 1
assert len(call('/personal/collections/' + folder['id'] + '/items')) == 1
assert call('/personal/export')['records'][0]['note'] == 'Synthetic personal note'
assert call('/stats')['works'] == 9

system = call('/system/status')
assert system['database'] == 'connected'
assert all(s['status'] == 'recent' for s in system['services'].values()), system
assert any(e['event'] == 'login_success' for e in call('/system/security-events'))

assert call('/system/status')['plugin_boundary'] == 'offline_container_and_trusted_online_process'
