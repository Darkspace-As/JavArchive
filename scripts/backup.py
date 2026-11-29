"""Host-side backup utility. Restore creates a separate database only."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
DUMP = 'catalog.dump'
ENCRYPTED = 'catalog.dump.gpg'
NAME = re.compile(r'backup-\d{8}T\d{6}Z-[a-f0-9]{8}')
MANIFEST = 'manifest.json'


def compose(command, *, stdin=None, stdout=None):
    subprocess.run(['docker', 'compose', 'exec', '-T', 'db', 'sh', '-ec', *command],
                   cwd=ROOT, stdin=stdin, stdout=stdout, stderr=subprocess.DEVNULL,
                   check=True, timeout=1800)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def private_root(root):
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    if root.is_symlink() or not root.is_dir() or root.stat().st_mode & 0o077:
        raise ValueError('Backup directory must be private (chmod 700) and not a symlink')
    if shutil.disk_usage(root).free < 256 * 1024 * 1024:
        raise ValueError('Insufficient free space')


def key_file(path):
    if path is None or path.is_symlink() or not path.is_file():
        raise ValueError("Provide a private regular key file")
    mode = path.stat()
    if mode.st_mode & 0o077 or mode.st_size < 32 or mode.st_size > 4096:
        raise ValueError("Key file must be mode 0600 and contain a strong random passphrase")
    return path.resolve()


def crypt(source, destination, key, decrypt=False):
    # Fresh isolated GnuPG home; never share the user's agent/keyring.
    with tempfile.TemporaryDirectory(prefix="javarchive-gpg-") as home:
        command = ["gpg", "--homedir", home, "--batch", "--no-tty",
                   "--pinentry-mode", "loopback", "--passphrase-file", str(key_file(key)),
                   "--no-symkey-cache", "--output", str(destination)]
        command += ["--decrypt"] if decrypt else [
            "--symmetric", "--cipher-algo", "AES256", "--compress-algo", "none",
            "--s2k-mode", "3", "--s2k-digest-algo", "SHA512", "--s2k-count", "65011712"]
        subprocess.run(command + [str(source)], stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       check=True, timeout=1800)
    os.chmod(destination, 0o600)


def create(root, run=compose, *, key=None):
    if key is not None:
        key_file(key)
    private_root(root)
    now = datetime.now(timezone.utc)
    name = 'backup-' + now.strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8]
    tmp = Path(tempfile.mkdtemp(prefix='.partial-', dir=root))
    try:
        path = tmp / DUMP
        with path.open('xb') as f:
            os.chmod(path, 0o600)
            run(['exec pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc '
                 '--no-owner --no-acl --exclude-table-data=public.admin_sessions '
                 '--exclude-table-data=public.service_heartbeats'], stdout=f)
            f.flush()
            os.fsync(f.fileno())
        if not path.stat().st_size:
            raise ValueError('Empty database backup')
        if key is not None:
            encrypted = tmp / ENCRYPTED
            crypt(path, encrypted, key)
            path.unlink()
            path = encrypted
        data = {'schema': 2 if key is not None else 1, 'created_at': now.isoformat(), 'file': path.name,
                'bytes': path.stat().st_size, 'sha256': digest(path)}
        meta = tmp / MANIFEST
        with meta.open('x', encoding='utf-8') as f:
            os.chmod(meta, 0o600)
            json.dump(data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        with path.open('rb') as f:
            os.fsync(f.fileno())
        final = root / name
        tmp.rename(final)
        return final
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)


def verify(folder):
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError('Invalid backup directory')
    meta = folder / MANIFEST
    if meta.is_symlink() or not meta.is_file() or meta.stat().st_size > 8192:
        raise ValueError('Invalid backup manifest')
    data = json.loads(meta.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError('Invalid backup manifest')
    if type(data.get('schema')) is not int or type(data.get('bytes')) is not int:
        raise ValueError('Invalid manifest fields')
    if not isinstance(data.get('created_at'), str):
        raise ValueError('Invalid backup timestamp')
    if datetime.fromisoformat(data['created_at']).tzinfo is None:
        raise ValueError('Missing timezone')
    expected = {1: DUMP, 2: ENCRYPTED}.get(data.get('schema'))
    if expected is None or data.get('file') != expected:
        raise ValueError('Unsupported backup format')
    path = folder / expected
    if any(p.is_symlink() or not p.is_file() for p in (path, meta)):
        raise ValueError('Invalid backup files')
    if meta.stat().st_size > 8192:
        raise ValueError('Invalid backup manifest')
    if (not re.fullmatch(r'[a-f0-9]{64}', str(data.get('sha256', ''))) or
            data.get('bytes') != path.stat().st_size or not path.stat().st_size or
            digest(path) != data['sha256']):
        raise ValueError('Backup checksum or size mismatch')
    return data


def restore_new(folder, run=compose, *, key=None):
    data = verify(folder)
    if data['schema'] == 2:
        key_file(key)
        with tempfile.TemporaryDirectory(prefix='javarchive-restore-') as temp:
            plain = Path(temp) / DUMP
            crypt(folder / ENCRYPTED, plain, key, decrypt=True)
            return restore_plain(plain, run)
    return restore_plain(folder / DUMP, run)


def restore_plain(path, run):
    target = 'javarchive_restore_' + uuid4().hex[:16]
    run(['test "$1" != "$POSTGRES_DB" && exec createdb -U "$POSTGRES_USER" '
         '-T template0 "$1"', 'restore', target])
    try:
        with path.open('rb') as f:
            run(['exec pg_restore -U "$POSTGRES_USER" -d "$1" --no-owner --no-acl '
                 '--single-transaction --exit-on-error', 'restore', target], stdin=f)
    except Exception as exc:
        raise RuntimeError(f'Restore failed; isolated database {target} was not activated') from exc
    return target


def inventory(root):
    rows = []
    if not root.exists():
        return rows
    for folder in sorted(root.iterdir(), reverse=True):
        if not NAME.fullmatch(folder.name):
            continue
        try:
            data = verify(folder)
            rows.append({"name": folder.name, "created_at": data["created_at"],
                         "bytes": data["bytes"], "encrypted": data["schema"] == 2,
                         "verified": True})
        except (OSError, ValueError, KeyError, TypeError):
            rows.append({"name": folder.name, "verified": False})
    rows.sort(key=lambda row: (row.get('created_at', ''), row['name']), reverse=True)
    return rows


def retention(root, keep, apply=False):
    if keep < 2:
        raise ValueError("Keep at least two backups")
    private_root(root)
    rows = inventory(root)
    if any(not row["verified"] for row in rows):
        raise ValueError("Unverified backup exists; inspect before pruning")
    # Never automatically remove legacy plaintext backups.
    encrypted = [row for row in rows if row["encrypted"]]
    candidates = [row["name"] for row in encrypted[keep:]]
    if apply:
        for name in candidates:
            folder = root / name
            data = verify(folder)
            if data["schema"] != 2 or set(p.name for p in folder.iterdir()) != {ENCRYPTED, MANIFEST}:
                raise ValueError("Backup directory changed or contains unexpected files")
        for name in candidates:
            shutil.rmtree(root / name)
    return candidates


def publish_status(root, status_dir, outcome, hours=None):
    if status_dir is None:
        return
    if status_dir.is_symlink() or not status_dir.is_dir():
        raise ValueError("Create a dedicated backup status directory first")
    rows = inventory(root)
    verified = [r for r in rows if r["verified"]]
    # Only aggregate metadata is exposed; never keys, paths, or dump contents.
    report = {"schema": 1, "checked_at": datetime.now(timezone.utc).isoformat(),
              "outcome": outcome, "schedule_hours": hours,
              "count": len(rows), "verified_count": len(verified),
              "encrypted_count": sum(r["encrypted"] for r in verified),
              "total_bytes": sum(r["bytes"] for r in verified),
              "latest": next(iter(verified), {}).get("created_at")}
    with tempfile.NamedTemporaryFile(mode="w", dir=status_dir, delete=False) as f:
        name = Path(f.name)
        try:
            json.dump(report, f)
            f.flush()
            os.fsync(f.fileno())
            os.chmod(name, 0o644)
            name.replace(status_dir / "status.json")
        finally:
            name.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT / 'backups')
    parser.add_argument('--key-file', type=Path)
    parser.add_argument('--status-dir', type=Path)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('create')
    sub.add_parser('list')
    prune = sub.add_parser('prune')
    prune.add_argument('--keep', type=int, required=True)
    prune.add_argument('--apply', action='store_true')
    verify_parser = sub.add_parser('verify')
    verify_parser.add_argument('folder', type=Path)
    restore_parser = sub.add_parser('restore-new')
    restore_parser.add_argument('folder', type=Path)
    restore_parser.add_argument('--confirm-trusted-backup', action='store_true', required=True)
    loop = sub.add_parser('loop')
    loop.add_argument('--hours', type=int, default=24, choices=range(1, 169))
    args = parser.parse_args()
    os.umask(0o077)
    try:
        if args.action == 'create':
            print(create(args.root, key=args.key_file), flush=True)
            publish_status(args.root, args.status_dir, 'success')
        elif args.action == 'list':
            print(json.dumps(inventory(args.root), indent=2))
            publish_status(args.root, args.status_dir, 'inventory')
        elif args.action == 'prune':
            print(json.dumps({'applied': args.apply, 'candidates': retention(args.root, args.keep, args.apply)}))
            publish_status(args.root, args.status_dir, 'inventory')
        elif args.action == 'verify':
            print(json.dumps(verify(args.folder), indent=2))
        elif args.action == 'restore-new':
            print('Restored to isolated database:', restore_new(args.folder, key=args.key_file))
        else:
            while True:
                print(create(args.root, key=args.key_file), flush=True)
                publish_status(args.root, args.status_dir, 'success', args.hours)
                time.sleep(args.hours * 3600)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        try:
            publish_status(args.root, args.status_dir, 'failed')
        except (OSError, ValueError, RuntimeError):
            pass
        parser.exit(1, f'Backup operation failed ({type(exc).__name__}). Inspect local configuration.\n'
                    + (str(exc) + '\n' if isinstance(exc, RuntimeError) else ''))


if __name__ == '__main__':
    main()
