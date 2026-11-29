"""Run ONLY inside disposable CI Compose project, after synthetic catalog smoke."""
import os
import subprocess
import tempfile
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backup

if os.getenv('JAVARCHIVE_CI_SMOKE') != '1' or not os.getenv('POSTGRES_DB', '').endswith('_ci_test'):
    raise SystemExit('Refusing backup smoke outside disposable CI database')

with tempfile.TemporaryDirectory() as directory:
    folder = backup.create(Path(directory) / "private")
    backup.verify(folder)
    target = backup.restore_new(folder)
    result = subprocess.check_output([
        "docker", "compose", "exec", "-T", "db", "sh", "-ec",
        'exec psql -U "$POSTGRES_USER" -d "$1" -At -v ON_ERROR_STOP=1 '
        '-c "SELECT count(*) FROM works" -c "SELECT count(*) FROM admin_sessions" '
        '-c "SELECT count(*) FROM personal_records"', "check", target,
    ], cwd=backup.ROOT, text=True)
    assert result.splitlines() == ["9", "0", "1"], result
    print("Isolated restore validated; CI teardown removes disposable database volume.")
