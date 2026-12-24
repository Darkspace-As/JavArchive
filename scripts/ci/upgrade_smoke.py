"""Disposable CI: seed an old schema, migrate it, verify existing data survives."""
import os
import subprocess
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]


def docker(*args):
    return subprocess.check_output(["docker", "compose", *args], cwd=ROOT, text=True).strip()


def main():
    project = os.getenv("COMPOSE_PROJECT_NAME", "")
    primary = os.getenv("POSTGRES_DB", "")
    if (os.getenv("JAVARCHIVE_CI_SMOKE") != "1" or not primary.endswith("_ci_test")
            or not project.startswith("javarchive-ci-")):
        raise SystemExit("Upgrade smoke requires disposable CI Compose project")
    target = "javarchive_upgrade_" + uuid4().hex[:16] + "_ci_test"
    docker("exec", "-T", "db", "sh", "-ec",
           'test "$1" != "$POSTGRES_DB" && exec createdb -U "$POSTGRES_USER" -T template0 "$1"',
           "upgrade", target)

    def migrate(revision):
        docker("run", "--rm", "--no-deps", "-T", "-e", "POSTGRES_DB=" + target,
               "migrate", "alembic", "upgrade", revision)

    def sql(statement):
        return docker("exec", "-T", "db", "sh", "-ec",
                      'exec psql -U "$POSTGRES_USER" -d "$1" -Atq -v ON_ERROR_STOP=1 -c "$2"',
                      "upgrade", target, statement)

    migrate("0001_catalog")
    id_ = str(uuid4())
    sql(f"INSERT INTO works(id,title,description) VALUES ('{id_}',"
        "'Synthetic legacy record','preserve this fixture');"
        f"INSERT INTO work_identifiers(work_id,namespace,value) VALUES ('{id_}',"
        "'fixture','legacy-001');")
    migrate("0013_plugin_approvals")
    revision = str(uuid4())
    sql("INSERT INTO personal_records(work_id,favorite,rating,note,personal_tags,revision) "
        f"VALUES ('{id_}',TRUE,8,'keep this note','[]','{revision}')")
    migrate("head")
    assert sql("SELECT version_num FROM alembic_version") == "0014_personal_viewings"
    assert sql(f"SELECT title || '|' || description FROM works WHERE id='{id_}'") == (
        "Synthetic legacy record|preserve this fixture")
    assert sql(f"SELECT namespace || ':' || value FROM work_identifiers WHERE work_id='{id_}'") == (
        "fixture:legacy-001")
    assert sql("SELECT count(*) FROM personal_records") == "1"
    assert sql(f"SELECT count(*) FROM personal_records WHERE work_id='{id_}' "
               f"AND favorite AND rating=8 AND note='keep this note' AND revision='{revision}'") == "1"
    assert sql("SELECT count(*) FROM personal_viewings") == "0"
    assert sql("SELECT count(*) FROM security_events") == "0"
    migrate("head")
    assert sql("SELECT count(*) FROM works") == "1"
    print("Upgrade smoke: old schema, preserved record, fourteen revisions, repeat upgrade verified.")
    # CI's existing teardown removes the isolated database volume; never drop a user database.


if __name__ == "__main__":
    main()
