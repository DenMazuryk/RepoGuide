#!/usr/bin/env python3
"""PreToolUse hook on Bash: stop a `git commit` while the check chain is red for the changed code.

Which checks run is decided from every uncommitted path (staged or not), because commands like
`git add … && git commit …` stage files only after this hook runs:
- no change under backend/ or migrations/  -> no check (docs, plugin, config commits pass)
- one context's code or tests only         -> feature-tests `check.sh <context> all`
- app/shared, migrations, main.py, several contexts or other backend files -> `check.sh <any> full`

Exit 2 blocks the commit and returns the failing steps to Claude. Every run is appended to
<project>/.claude/logs/commit-gate.jsonl (gitignored) so blocks can be counted for the log.
"""

import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

CONTEXTS = ("identity", "sources", "indexing", "knowledge")
COMMIT_RE = re.compile(r"(?:^\s*|[;&|(]\s*)git\s+(?:-C\s+\S+\s+)?commit(?![\w-])", re.MULTILINE)
APP_RE = re.compile(r"^backend/app/(?P<ctx>[a-z_]+)/")
TEST_RE = re.compile(r"^backend/tests/(?:unit|integration)/test_(?P<ctx>[a-z]+)_")
CHECK = Path(__file__).resolve().parents[1] / "skills" / "feature-tests" / "scripts" / "check.sh"


def changed_paths(root: Path) -> list[str]:
    out = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    paths = []
    for line in out.splitlines():
        path = line[3:]
        paths.append(path.split(" -> ")[-1])  # renames: keep the new path
    return paths


def plan(paths: list[str]) -> tuple[str, str] | None:
    """(context, scope) for check.sh, or None when nothing needs checking."""
    relevant = [p for p in paths if p.startswith(("backend/", "migrations/"))]
    if not relevant:
        return None
    contexts: set[str] = set()
    for path in relevant:
        match = APP_RE.match(path) or TEST_RE.match(path)
        if match and match.group("ctx") in CONTEXTS:
            contexts.add(match.group("ctx"))
        else:
            return ("identity", "full")  # shared code, migrations, fakes, config: run everything
    if len(contexts) == 1:
        return (contexts.pop(), "all")
    return ("identity", "full")


def record(root: Path, entry: dict[str, object]) -> None:
    try:
        log = root / ".claude" / "logs" / "commit-gate.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a") as f:
            f.write(json.dumps(entry) + "\n")
    except OSError:
        pass


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    command = str((payload.get("tool_input") or {}).get("command", ""))
    if not COMMIT_RE.search(command):
        return 0
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    entry: dict[str, object] = {
        "ts": dt.datetime.now().isoformat(timespec="seconds"),
        "command": command[:200],
    }
    try:
        paths = changed_paths(root)
    except (subprocess.CalledProcessError, OSError):
        record(root, {**entry, "decision": "skip", "reason": "not a git repo"})
        return 0
    target = plan(paths)
    if target is None:
        record(root, {**entry, "decision": "pass", "reason": "no backend or migration changes"})
        return 0

    context, scope = target
    started = time.monotonic()
    result = subprocess.run(
        ["bash", str(CHECK), context, scope], cwd=root, capture_output=True, text=True
    )
    seconds = round(time.monotonic() - started, 1)
    summary = result.stdout[result.stdout.rfind("check.sh ") :].strip()
    failed = [
        line.split()[0] + " " + line.split()[1]
        for line in summary.splitlines()
        if line.rstrip().endswith("FAIL")
    ]
    decision = "block" if result.returncode != 0 else "pass"
    record(
        root,
        {
            **entry,
            "decision": decision,
            "check": f"{context} {scope}",
            "seconds": seconds,
            "failed": failed,
        },
    )
    if result.returncode == 0:
        return 0
    print(
        f"Blocked by repoguide-dev commit gate: `check.sh {context} {scope}` is red "
        f"({seconds}s).\n{result.stdout[-3000:]}\n"
        "Fix the failing steps, re-run /repoguide-dev:feature-tests, then commit again. "
        "Never weaken a test or a contract to get past the gate.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
