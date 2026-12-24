import json
import subprocess

import pytest

from backup_validation import DUMP, ENCRYPTED, check_archive, parse_manifest, verified_dump


def manifest(**changes):
    return {'schema': 1, 'created_at': '2026-01-01T00:00:00+00:00', 'file': DUMP,
            'bytes': 12, 'sha256': 'a' * 64, **changes}


def encoded(**changes):
    return json.dumps(manifest(**changes)).encode()


@pytest.mark.parametrize('schema,file', [(1, DUMP), (2, ENCRYPTED)])
def test_supported_manifest(schema, file):
    assert parse_manifest(encoded(schema=schema, file=file)) == manifest(schema=schema, file=file)


@pytest.mark.parametrize('changes', [
    {'schema': True}, {'schema': 3}, {'bytes': True}, {'bytes': 0}, {'bytes': -1},
    {'file': '../catalog.dump'}, {'schema': 2}, {'sha256': 'x' * 64}, {'sha256': 0},
    {'created_at': '2026-01-01'}, {'created_at': None}, {'extra': 'unexpected'},
])
def test_invalid_manifest(changes):
    with pytest.raises(ValueError):
        parse_manifest(encoded(**changes))


@pytest.mark.parametrize('raw', [b'{}', b'[]', b'\xff', b' ' * 8193,
                                 b'{"schema": 1, "schema": 2}'])
def test_invalid_manifest_encoding(raw):
    with pytest.raises(ValueError):
        parse_manifest(raw)


def test_checksum_failure_stops_before_decryption(tmp_path):
    def reject(_):
        raise ValueError('checksum failed')

    def decrypt(*args, **kwargs):
        pytest.fail('must not decrypt an unverified archive')

    with pytest.raises(ValueError, match='checksum failed'):
        with verified_dump(tmp_path, verify=reject, decrypt=decrypt):
            pytest.fail('must not expose an unverified archive')


def test_plain_archive_inspection_has_no_database_target(tmp_path):
    source = tmp_path / DUMP
    source.write_bytes(b'fixture')
    calls = []

    def run(command, *, stdin, stdout):
        assert stdin.read() == b'fixture'
        assert stdout == subprocess.DEVNULL
        calls.append(command)

    with verified_dump(tmp_path, verify=lambda _: manifest(), decrypt=None) as (path, data):
        assert path == source and data['schema'] == 1
        check_archive(path, run)
    assert calls == [['exec pg_restore --list']]
    assert source.read_bytes() == b'fixture'


@pytest.mark.parametrize('fail', [False, True])
def test_encrypted_archive_temp_cleanup(tmp_path, fail):
    source = tmp_path / ENCRYPTED
    source.write_bytes(b'ciphertext')
    seen = []

    def decrypt(src, dst, key, *, decrypt):
        assert src == source and key == 'fixture-key' and decrypt is True
        seen.append(dst)
        dst.write_bytes(b'plaintext fixture')
        if fail:
            raise ValueError('decryption failed')

    def inspect():
        with verified_dump(tmp_path, verify=lambda _: manifest(schema=2, file=ENCRYPTED),
                           decrypt=decrypt, key='fixture-key') as (path, data):
            assert path.read_bytes() == b'plaintext fixture' and data['schema'] == 2

    if fail:
        with pytest.raises(ValueError, match='decryption failed'):
            inspect()
    else:
        inspect()
    assert len(seen) == 1 and not seen[0].parent.exists()
    assert source.read_bytes() == b'ciphertext'
