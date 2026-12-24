"""Validate trusted backup manifests and inspect archive TOCs without restoring."""
import json
import re
import subprocess
import tempfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

DUMP = 'catalog.dump'
ENCRYPTED = 'catalog.dump.gpg'
MANIFEST_LIMIT = 8192
FIELDS = {'schema', 'created_at', 'file', 'bytes', 'sha256'}


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate backup manifest field')
        result[key] = value
    return result


def parse_manifest(raw):
    if len(raw) > MANIFEST_LIMIT:
        raise ValueError('Oversized backup manifest')
    data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_fields)
    if not isinstance(data, dict) or set(data) != FIELDS:
        raise ValueError('Invalid backup manifest fields')
    if type(data['schema']) is not int or type(data['bytes']) is not int or data['bytes'] <= 0:
        raise ValueError('Invalid backup manifest types or size')
    expected = {1: DUMP, 2: ENCRYPTED}.get(data['schema'])
    if expected is None or data['file'] != expected:
        raise ValueError('Unsupported backup format')
    if not isinstance(data['created_at'], str):
        raise ValueError('Invalid backup timestamp')
    if datetime.fromisoformat(data['created_at']).utcoffset() is None:
        raise ValueError('Missing timezone')
    if not isinstance(data['sha256'], str) or not re.fullmatch(r'[a-f0-9]{64}', data['sha256']):
        raise ValueError('Invalid backup checksum')
    return data


@contextmanager
def verified_dump(folder, *, verify, decrypt, key=None):
    """Use one verified/decrypted archive for inspection and subsequent restore."""
    data = verify(folder)
    source = folder / data['file']
    if data['schema'] == 1:
        yield source, data
        return
    with tempfile.TemporaryDirectory(prefix='javarchive-restore-') as temp:
        plain = Path(temp) / DUMP
        decrypt(source, plain, key, decrypt=True)
        yield plain, data


def check_archive(path, run):
    # Listing the TOC does not execute SQL or connect to a target database.
    # Do not print TOC object names; this is not a complete data-block check.
    with path.open('rb') as stream:
        run(['exec pg_restore --list'], stdin=stream, stdout=subprocess.DEVNULL)
