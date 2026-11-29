"""Read-only upgrade planning against explicitly trusted local Git refs."""
import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True,
                                   stderr=subprocess.DEVNULL, timeout=30).strip()


def plan(target, run=git):
    if not re.fullmatch(r"v?\d+\.\d+\.\d+(?:-rc\.\d+)?|[a-f0-9]{7,40}", target):
        raise ValueError("Use an explicit version tag or commit SHA")
    if run("status", "--porcelain"):
        raise ValueError("Working tree is not clean; preserve changes first")
    current = run("rev-parse", "HEAD")
    dest = run("rev-parse", "--verify", target+"^{commit}")
    if current == dest:
        raise ValueError("Target is already checked out")
    return {"current_commit": current, "target_commit": dest,
            "steps": ["Drain tasks and stop all writers",
                      "Create and verify encrypted backup; save deployment configuration",
                      "Restore into a separate database, retain original",
                      "Test target in isolated Compose project with independent volumes",
                      "Manually approve cutover only after acceptance",
                      "On failure stop new writers; revert prior code and original database",
                      "Account for post-cutover writes before rollback; never silently discard"],
            "applied": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="Local trusted version tag or commit SHA")
    args = parser.parse_args()
    try:
        print(json.dumps(plan(args.target), indent=2))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Preflight failed: {type(exc).__name__}\n")


if __name__ == "__main__":
    main()
