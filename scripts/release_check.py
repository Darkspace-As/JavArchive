"""Static release consistency check; never marks a release stable."""
import ast
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.0.0-rc.9"
PY_VERSION = "1.0.0rc9"
HEAD = "0014_personal_viewings"


def check(root=ROOT):
    problems = []
    for path, expected in (
        ("backend/app/main.py", VERSION),
        ("backend/app/api/health.py", VERSION),
        ("frontend/src/main.tsx", VERSION),
        ("frontend/public/sw.js", VERSION),
    ):
        if expected not in (root / path).read_text(encoding="utf-8"):
            problems.append("Version mismatch: " + path)
    with (root / "backend/pyproject.toml").open("rb") as f:
        if tomllib.load(f)["project"]["version"] != PY_VERSION:
            problems.append("Python version mismatch")
    if json.loads((root / "frontend/package.json").read_text())["version"] != VERSION:
        problems.append("Frontend version mismatch")
    revisions = {}
    migrations = root / "backend/migrations/versions"
    for file in sorted(migrations.glob("*.py")):
        values = {}
        for node in ast.parse(file.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id in ("revision", "down_revision"):
                        values[target.id] = ast.literal_eval(node.value)
        if "revision" not in values:
            continue
        revision = values["revision"]
        if revision in revisions or "down_revision" not in values:
            problems.append("Invalid or duplicate migration: " + file.name)
        revisions[revision] = values.get("down_revision")
    seen = set()
    cursor = HEAD
    while cursor is not None:
        if cursor in seen or cursor not in revisions:
            problems.append("Broken migration chain at " + cursor)
            break
        seen.add(cursor)
        cursor = revisions[cursor]
    if set(revisions) != seen:
        problems.append("Disconnected migration revisions")
    if len(seen) != 14:
        problems.append("Expected fourteen migrations")
    for path in ("compose.yaml", "README.md", "docs/SECURITY.md",
                 "docs/deployment/backup.md", "docs/deployment/private-access.md",
                 "docs/development/release-acceptance.md", "docs/guide/user-guide.md"):
        if not (root / path).is_file():
            problems.append("Missing: " + path)
    for folder in ("backend/app", "backend/migrations", "backend/tests", "scripts"):
        for file in (root / folder).rglob("*.py"):
            if any(part in ("__pycache__", ".venv") for part in file.parts):
                continue
            try:
                ast.parse(file.read_text(encoding="utf-8"), filename=str(file))
            except SyntaxError:
                problems.append("Syntax error: " + str(file.relative_to(root)))
    return problems


if __name__ == "__main__":
    issues = check()
    if issues:
        raise SystemExit("\n".join(issues))
    print("Candidate version, migration chain, required documents and Python syntax checked.")
    print("Static checks do not prove runtime, security or release readiness.")
