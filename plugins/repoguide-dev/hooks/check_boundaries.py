#!/usr/bin/env python3
"""PreToolUse hook: block an Edit/Write/MultiEdit that adds an import breaking the module rules.

Mirrors backend/.importlinter so a violation is stopped at edit time instead of at `make lint`:
- a bounded context never imports another context;
- inside a context imports point inward: domain <- app <- infra (module.py may import all of it);
- domain/ imports no frameworks, DB drivers, HTTP clients, or app.shared.db/http/events;
- app.shared never imports a context.

Only the text being written is checked (new_string / content), so old violations elsewhere in
the file never block an unrelated edit. Exit 2 blocks the tool call; stderr goes back to Claude.
"""

import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

CONTEXTS = ("identity", "sources", "indexing", "knowledge")
DOMAIN_FORBIDDEN = (
    "fastapi",
    "starlette",
    "pydantic",
    "sqlalchemy",
    "asyncpg",
    "httpx",
    "anthropic",
    "app.shared.db",
    "app.shared.http",
    "app.shared.events",
)
PATH_RE = re.compile(r"backend/app/(?P<pkg>[a-z_]+)/(?P<rest>.*\.py)$")
FROM_RE = re.compile(r"^\s*from\s+([A-Za-z_][\w.]*)\s+import\b")
IMPORT_RE = re.compile(r"^\s*import\s+(.+)$")


def imported_modules(text: str) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if m := FROM_RE.match(line):
            found.append((lineno, m.group(1)))
        elif m := IMPORT_RE.match(line):
            for part in m.group(1).split(","):
                name = part.strip().split(" as ")[0].strip()
                if name:
                    found.append((lineno, name))
    return found


def is_under(module: str, prefix: str) -> bool:
    return module == prefix or module.startswith(prefix + ".")


def violations(path: str, text: str) -> list[str]:
    m = PATH_RE.search(path.replace("\\", "/"))
    if not m:
        return []
    pkg, rest = m.group("pkg"), m.group("rest")
    layer = rest.split("/", 1)[0] if "/" in rest else rest.removesuffix(".py")
    problems: list[str] = []

    for lineno, mod in imported_modules(text):
        if pkg == "shared":
            for bc in CONTEXTS:
                if is_under(mod, f"app.{bc}"):
                    problems.append(
                        f"line {lineno}: app.shared must not import a context (`{mod}`)."
                    )
            continue
        if pkg not in CONTEXTS:
            continue
        for bc in CONTEXTS:
            if bc != pkg and is_under(mod, f"app.{bc}"):
                problems.append(
                    f"line {lineno}: context `{pkg}` must not import context `{bc}` (`{mod}`). "
                    "Publish or subscribe to an event on app.shared.events.bus instead."
                )
        if layer == "domain":
            for own in ("app", "infra"):
                if is_under(mod, f"app.{pkg}.{own}"):
                    problems.append(
                        f"line {lineno}: `{pkg}/domain` must not import its own `{own}/` (`{mod}`)."
                    )
            for banned in DOMAIN_FORBIDDEN:
                if is_under(mod, banned):
                    problems.append(
                        f"line {lineno}: `{pkg}/domain` must stay framework-free (`{mod}`). "
                        "Define a Protocol port in domain/ and put the adapter in infra/."
                    )
        elif layer == "app" and is_under(mod, f"app.{pkg}.infra"):
            problems.append(
                f"line {lineno}: `{pkg}/app` must not import its own `infra/` (`{mod}`). "
                "Depend on the domain port; wire the adapter in module.py."
            )
    return problems


def written_text(tool_name: str, tool_input: dict[str, object]) -> str:
    if tool_name == "Write":
        return str(tool_input.get("content", ""))
    if tool_name == "Edit":
        return str(tool_input.get("new_string", ""))
    if tool_name == "MultiEdit":
        edits = tool_input.get("edits", [])
        if isinstance(edits, list):
            return "\n".join(str(e.get("new_string", "")) for e in edits if isinstance(e, dict))
    return ""


def record(tool: str, path: str, decision: str, problems: list[str]) -> None:
    """Append one JSON line per run to <project>/.claude/logs/boundary-hook.jsonl (gitignored).

    Gives exact counts of runs, checks and blocks for LOG.md. Logging must never break an edit.
    """
    try:
        project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
        log = project / ".claude" / "logs" / "boundary-hook.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "ts": dt.datetime.now().isoformat(timespec="seconds"),
            "tool": tool,
            "path": path,
            "decision": decision,
            "problems": problems,
        }
        with log.open("a") as f:
            f.write(json.dumps(entry) + "\n")
    except OSError:
        pass


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0  # never break the session on a malformed payload
    tool = str(payload.get("tool_name", ""))
    tool_input = payload.get("tool_input") or {}
    path = str(tool_input.get("file_path", ""))
    problems = violations(path, written_text(tool, tool_input))
    in_scope = PATH_RE.search(path.replace("\\", "/")) is not None
    record(tool, path, "block" if problems else ("allow" if in_scope else "skip"), problems)
    if not problems:
        return 0
    print(
        f"Blocked by repoguide-dev boundary hook ({path}):\n- "
        + "\n- ".join(problems)
        + "\nRules: AGENTS.md > Dependency rule; enforced later by backend/.importlinter. "
        "Fix the import, never weaken the contract.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
