"""Run 100k synthetic benchmark in a separate empty CI database."""
import os
import subprocess
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]


def main():
    if (os.getenv("JAVARCHIVE_CI_SMOKE") != "1"
            or not os.getenv("POSTGRES_DB", "").endswith("_ci_test")
            or not os.getenv("COMPOSE_PROJECT_NAME", "").startswith("javarchive-ci-")):
        raise SystemExit("Benchmark requires disposable CI project")
    name = "javarchive_bench_" + uuid4().hex[:16] + "_test"

    def run(*args):
        subprocess.run(["docker", "compose", *args], cwd=ROOT, check=True, timeout=600)

    run("exec", "-T", "db", "sh", "-ec",
        'test "$1" != "$POSTGRES_DB" && exec createdb -U "$POSTGRES_USER" -T template0 "$1"',
        "bench", name)
    env = ("run", "--rm", "--no-deps", "-T", "-e", "POSTGRES_DB="+name, "migrate")
    run(*env, "alembic", "upgrade", "head")
    run("run", "--rm", "--no-deps", "-T", "-e", "POSTGRES_DB="+name,
        "-e", "JAVARCHIVE_BENCHMARK=1", "migrate", "python", "scripts/benchmark_search.py")


if __name__ == "__main__":
    main()
