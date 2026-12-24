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
    def restore(command, *, stdin=None, stdout=None):
        calls.append(command)
        if stdin:
            assert stdin.read() == b'PGDMP synthetic fixture'
    target = backup.restore_new(folder, restore)
    assert target.startswith('javarchive_restore_')
    assert calls[0] == ['exec pg_restore --list']
    assert calls[1][-1] == calls[2][-1] == target
    assert 'createdb' in calls[1][0] and 'pg_restore' in calls[2][0]
    assert '--single-transaction' in calls[2][0]
    assert '--clean' not in calls[2][0]


def test_reject_symlink(tmp_path):
    folder = backup.create(tmp_path / 'private', fake_dump)
    path = folder / backup.DUMP
    other = tmp_path / 'other'
    path.rename(other)
    path.symlink_to(other)
    with pytest.raises(ValueError):
        backup.verify(folder)


def test_encrypted_backup_restore_and_wrong_key(tmp_path):
    import shutil
    if not shutil.which("gpg"):
        pytest.fail("GnuPG required for encryption regression")
    key = tmp_path / "key"
    key.write_text("a synthetic passphrase for regression only 123456789")
    key.chmod(0o600)
    root = tmp_path / "private"
    folder = backup.create(root, fake_dump, key=key)
    assert backup.verify(folder)["schema"] == 2
    assert not (folder / backup.DUMP).exists()
    assert b"PGDMP synthetic fixture" not in (folder / backup.ENCRYPTED).read_bytes()
    calls = []
    def restore(command, *, stdin=None, stdout=None):
        calls.append(command)
        if stdin:
            assert stdin.read() == b"PGDMP synthetic fixture"
    wrong = tmp_path / "wrong"
    wrong.write_text("another synthetic passphrase that must fail 987654321")
    wrong.chmod(0o600)
    with pytest.raises(subprocess.CalledProcessError):
        backup.restore_new(folder, restore, key=wrong)
    assert not calls
    backup.restore_new(folder, restore, key=key)
    assert len(calls) == 3


def test_inventory_status_and_retention(tmp_path, monkeypatch):
    import json
    key = tmp_path / "key"
    key.write_text("fixture passphrase only 123456789012345678901234")
    key.chmod(0o600)
    monkeypatch.setattr(backup, "crypt", lambda src, dst, key: dst.write_bytes(b"fixture ciphertext"))
    root = tmp_path / "private"
    status = tmp_path / "status"
    status.mkdir()
    legacy = backup.create(root, fake_dump)
    for _ in range(3):
        backup.create(root, fake_dump, key=key)
    candidates = backup.retention(root, 2)
    assert len(candidates) == 1 and len(list(root.iterdir())) == 4
    backup.retention(root, 2, apply=True)
    assert legacy.exists() and len(list(root.iterdir())) == 3
    backup.publish_status(root, status, "success", 24)
    report = json.loads((status / "status.json").read_text())
    assert report["encrypted_count"] == 2 and report["count"] == 3
    assert report["schedule_hours"] == 24
    assert str(root) not in str(report) and "fixture passphrase" not in str(report)


def test_preflight_and_rejected_restore_do_not_create_database(tmp_path):
    folder = backup.create(tmp_path / 'private', fake_dump)
    calls = []

    def inspect(command, *, stdin, stdout):
        calls.append(command)
        assert stdin.read() == b'PGDMP synthetic fixture'
        assert stdout == subprocess.DEVNULL

    report = backup.preflight(folder, inspect)
    assert report == {"schema": 1, "encrypted": False, "checksum_verified": True,
                      "archive_toc_readable": True, "restored": False}
    assert calls == [['exec pg_restore --list']]

    def reject(command, *, stdin, stdout):
        assert command == ['exec pg_restore --list']
        raise subprocess.CalledProcessError(1, command)

    with pytest.raises(subprocess.CalledProcessError):
        backup.restore_new(folder, reject)

    (folder / backup.DUMP).write_bytes(b'corrupted')
    with pytest.raises(ValueError):
        backup.preflight(folder, lambda *args, **kwargs: pytest.fail('must not invoke pg_restore'))
