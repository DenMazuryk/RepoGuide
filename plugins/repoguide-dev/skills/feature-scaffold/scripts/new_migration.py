#!/usr/bin/env python3
"""Create the next numbered Alembic migration in RepoGuide's house style.

    new_migration.py "<what it does>" [--context <bc>]

Picks the next 4-digit revision id from migrations/versions/, links down_revision to the current head,
and writes YYYYMMDD_HHMM_<rev>_<slug>.py with empty upgrade()/downgrade() for raw SQL (op.execute).
Prints the created path. Refuses if the history has more than one head.
"""

import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

REV_RE = re.compile(r'^revision(?::\s*str)?\s*=\s*["\'](\w+)["\']', re.M)
DOWN_RE = re.compile(r'^down_revision(?:[^=]*)=\s*(?:["\'](\w+)["\']|None)', re.M)

TEMPLATE = '''"""{title}{context_note}.

Revision ID: {rev}
Revises: {down}
Create Date: {date}
"""

from collections.abc import Sequence

from alembic import op

revision: str = "{rev}"
down_revision: str | None = {down_literal}
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        -- TODO: forward SQL
        """
    )


def downgrade() -> None:
    op.execute(
        """
        -- TODO: undo everything upgrade() did
        """
    )
'''


def repo_root() -> Path:
    out = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True
    )
    return Path(out.stdout.strip())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("message", help='what the migration does, e.g. "create workspaces table"')
    parser.add_argument("--context", help="bounded context that owns the change")
    args = parser.parse_args()

    versions = repo_root() / "migrations" / "versions"
    revisions: dict[str, str | None] = {}
    for path in versions.glob("*.py"):
        text = path.read_text()
        rev, down = REV_RE.search(text), DOWN_RE.search(text)
        if rev:
            revisions[rev.group(1)] = down.group(1) if down and down.group(1) else None

    referenced = {d for d in revisions.values() if d}
    heads = sorted(r for r in revisions if r not in referenced)
    if len(heads) > 1:
        print(f"refusing: several heads {heads}; merge them first", file=sys.stderr)
        return 1
    numeric = [int(r) for r in revisions if r.isdigit()]
    rev = f"{(max(numeric) + 1) if numeric else 1:04d}"
    down = heads[0] if heads else None

    now = dt.datetime.now()
    slug = re.sub(r"[^a-z0-9]+", "_", args.message.lower()).strip("_")
    path = versions / f"{now:%Y%m%d_%H%M}_{rev}_{slug}.py"
    title = args.message[:1].upper() + args.message[1:]
    title = title.rstrip(".")
    path.write_text(
        TEMPLATE.format(
            title=title,
            context_note=f" ({args.context} context)" if args.context else "",
            rev=rev,
            down=down or "",
            down_literal=f'"{down}"' if down else "None",
            date=f"{now:%Y-%m-%d}",
        )
    )
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
