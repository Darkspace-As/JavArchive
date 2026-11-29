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


def create(root, run=compose):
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
        data = {'schema': 1, 'created_at': now.isoformat(), 'file': DUMP,
                'bytes': path.stat().st_size, 'sha256': digest(path)}
        meta = tmp / MANIFEST
        with meta.open('x', encoding='utf-8') as f:
            os.chmod(meta, 0o600)
            json.dump(data, f, indent=2)
            f.flush()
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
    path, meta = folder / DUMP, folder / MANIFEST
    if any(p.is_symlink() or not p.is_file() for p in (path, meta)):
        raise ValueError('Invalid backup files')
    if meta.stat().st_size > 8192:
        raise ValueError('Invalid backup manifest')
    data = json.loads(meta.read_text(encoding='utf-8'))
    if (data.get('schema') != 1 or data.get('file') != DUMP or
            not re.fullmatch(r'[a-f0-9]{64}', str(data.get('sha256', ''))) or
            data.get('bytes') != path.stat().st_size or not path.stat().st_size or
            digest(path) != data['sha256']):
        raise ValueError('Backup checksum or size mismatch')
    return data


def restore_new(folder, run=compose):
    verify(folder)
    target = 'javarchive_restore_' + uuid4().hex[:16]
    run(['test "$1" != "$POSTGRES_DB" && exec createdb -U "$POSTGRES_USER" '
         '-T template0 "$1"', 'restore', target])
    try:
        with (folder / DUMP).open('rb') as f:
            run(['exec pg_restore -U "$POSTGRES_USER" -d "$1" --no-owner --no-acl '
                 '--single-transaction --exit-on-error', 'restore', target], stdin=f)
    except Exception as exc:
        raise RuntimeError(f'Restore failed; isolated database {target} was not activated') from exc
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT / 'backups')
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('create')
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
            print(create(args.root), flush=True)
        elif args.action == 'verify':
            print(json.dumps(verify(args.folder), indent=2))
        elif args.action == 'restore-new':
            print('Restored to isolated database:', restore_new(args.folder))
        else:
            while True:
                print(create(args.root), flush=True)
                time.sleep(args.hours * 3600)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        parser.exit(1, f'Backup operation failed ({type(exc).__name__}). Inspect local configuration.\n'
                    + (str(exc) + '\n' if isinstance(exc, RuntimeError) else ''))


if __name__ == '__main__':
    main()
