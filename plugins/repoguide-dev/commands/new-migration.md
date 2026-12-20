---
description: Create the next numbered Alembic migration in RepoGuide's house style, fill in its SQL, and prove it with an up/down/up round trip
argument-hint: "<what it does, e.g. create notion_pages table> [--context <bc>]"
allowed-tools: Bash(python3:*), Bash(bash:*), Read, Edit
---

Create a database migration for: $ARGUMENTS

1. Run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/feature-scaffold/scripts/new_migration.py" $ARGUMENTS`.
   It picks the next 4-digit revision id, chains `down_revision` to the current head, and prints the new
   file's path. If it refuses because there are several heads, stop and report that.
2. Open the printed file and replace both `-- TODO` blocks with raw SQL in `op.execute`, following
   `docs/bc-map.md` › Code conventions and the migration section of
   `${CLAUDE_PLUGIN_ROOT}/skills/feature-scaffold/conventions.md`:
   - `uuid PRIMARY KEY` with no default, `timestamptz NOT NULL` for times;
   - limits from the domain's `<ENTITY>_<FIELD>_MAX_LENGTH` constants (`varchar(N)`, `CHECK (length(btrim(col)) > 0)`);
   - an index for every column you filter by, a unique index for every uniqueness rule;
   - no FK to another context's table; say so in the docstring;
   - `downgrade()` undoes everything.
3. Run `bash "${CLAUDE_PLUGIN_ROOT}/skills/feature-scaffold/scripts/migration_roundtrip.sh" <table>` and show
   the `\d <table>` output.
4. Report the file, the revision chain (`000N-1 → 000N`), and the round-trip result. Don't commit.
