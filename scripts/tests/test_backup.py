import subprocess
import pytest
import backup


def fake_dump(command, *, stdout=None, stdin=None):
    assert 'pg_dump' in command[0]
    stdout.write(b'PGDMP synthetic fixture')


def test_create_verify_and_tamper(tmp_path):
    folder = backup.create(tmp_path / 'private', fake_dump)
    assert backup.verify(folder)['bytes'] == 23
    assert (folder / backup.DUMP).stat().st_mode & 0o077 == 0
    (folder / backup.DUMP).write_bytes(b'changed')
    with pytest.raises(ValueError):
        backup.verify(folder)


def test_failed_backup_cleanup(tmp_path):
    root = tmp_path / 'private'
    def fail(command, *, stdout=None):
        stdout.write(b'partial')
        raise subprocess.CalledProcessError(1, command)
    with pytest.raises(subprocess.CalledProcessError):
        backup.create(root, fail)
    assert list(root.iterdir()) == []


def test_restore_only_new_database(tmp_path):
    folder = backup.create(tmp_path / 'private', fake_dump)
    calls = []
    def restore(command, *, stdin=None):
        calls.append(command)
        if stdin:
            assert stdin.read() == b'PGDMP synthetic fixture'
    target = backup.restore_new(folder, restore)
    assert target.startswith('javarchive_restore_')
    assert calls[0][-1] == calls[1][-1] == target
    assert 'createdb' in calls[0][0] and 'pg_restore' in calls[1][0]
    assert '--single-transaction' in calls[1][0]
    assert '--clean' not in calls[1][0]


def test_reject_symlink(tmp_path):
    folder = backup.create(tmp_path / 'private', fake_dump)
    path = folder / backup.DUMP
    other = tmp_path / 'other'
    path.rename(other)
    path.symlink_to(other)
    with pytest.raises(ValueError):
        backup.verify(folder)
