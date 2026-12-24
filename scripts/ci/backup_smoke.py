"""Run ONLY inside disposable CI Compose project, after synthetic catalog smoke."""
import os
import secrets
import subprocess
import tempfile
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backup

if os.getenv('JAVARCHIVE_CI_SMOKE') != '1' or not os.getenv('POSTGRES_DB', '').endswith('_ci_test'):
    raise SystemExit('Refusing backup smoke outside disposable CI database')

with tempfile.TemporaryDirectory() as directory:
    key = Path(directory) / "key"
    key.write_text(secrets.token_hex(32))
    key.chmod(0o600)
    folder = backup.create(Path(directory) / "private", key=key)
    backup.verify(folder)
    assert backup.verify(folder)['schema'] == 2
    report = backup.preflight(folder, key=key)
    assert report['archive_toc_readable'] and not report['restored']
    target = backup.restore_new(folder, key=key)
    result = subprocess.check_output([
        "docker", "compose", "exec", "-T", "db", "sh", "-ec",
        'exec psql -U "$POSTGRES_USER" -d "$1" -At -v ON_ERROR_STOP=1 '
        '-c "SELECT count(*) FROM works" -c "SELECT count(*) FROM admin_sessions" '
        '-c "SELECT count(*) FROM personal_records" '
        '-c "SELECT count(*) FROM personal_viewings" '
        '-c "SELECT viewed_on FROM personal_viewings"', "check", target,
    ], cwd=backup.ROOT, text=True)
    assert result.splitlines() == ["9", "0", "1", "1", "2026-01-01"], result
    print("Encrypted isolated restore validated; CI teardown removes disposable database volume.")
