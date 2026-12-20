# repoguide-dev — RepoGuide's own dev workflow plugin

Built from stage 1's hand-made Workspace slice ([LOG.md](../../LOG.md)). Each part answers something
that was repeated or broke there.

| Part | Type | Replaces (LOG.md) |
|---|---|---|
| `/repoguide-dev:feature-scaffold <context> <Entity>` | skill | the 4 "Add <layer> … with tests" prompts (#2, #5, #7, #9), the migration routine (step 4), 3 hand-copied fixtures, and the decisions made mid-flight (snags #1, #4–7) |
| `/repoguide-dev:feature-tests <context> [scope]` | skill + `check.sh` | the 4 "Run tests, lint, typecheck" prompts (#3, #6, #8, #10); the `tail`-hidden lint output; mypy not covering tests |
| `/repoguide-dev:feature-ship` | skill + `preflight.sh` | the 5 ship prompts (#11–15) and blockers #8 (push denied) and #9 (`gh` missing) |
| boundary hook | `PreToolUse` on Edit/Write/MultiEdit | catches cross-context and wrong-layer imports at edit time, not at `make lint` |
| `pattern-scout` | read-only sub-agent | the convention digging before each layer (reading shared/errors, bc-map, conftest, pytest config) |

There is no MCP server: stage 1 never went to an external service by hand. GitHub went through `git`/`gh`.

## Install

From the repo root, in Claude Code:

```
/plugin marketplace add ./
/plugin install repoguide-dev@repoguide
```

Or for one session only, without installing: `claude --plugin-dir plugins/repoguide-dev`.

## Layout

```
plugins/repoguide-dev/
  .claude-plugin/plugin.json
  hooks/hooks.json, check_boundaries.py         boundary hook (mirrors backend/.importlinter)
  agents/pattern-scout.md                       closest-slice finder, read-only
  skills/feature-scaffold/SKILL.md              step 0 plan, then layers 1–5, then the gate
                       conventions.md           per-layer how-to (decisions: bc-map)
                       scripts/new_migration.py next numbered migration in house style
                       scripts/migration_roundtrip.sh
                       templates/conftest_integration.py.tmpl   shared db_conn / make_api_client
                       templates/test_table_matches_db.py.tmpl  domain limits = DB = Core Table
                       templates/test_repository_contract.py.tmpl  one suite for fake + Postgres
  skills/feature-tests/SKILL.md, scripts/check.sh
  skills/feature-ship/SKILL.md, scripts/preflight.sh
```

## Keep in sync

- `hooks/check_boundaries.py` mirrors `backend/.importlinter`. When a context or contract changes, update both.
- Decisions live in `docs/bc-map.md`, section "Code conventions (every BC)". `conventions.md` holds only the
  per-layer how-to and points to bc-map. When the two disagree, bc-map wins: update conventions.md.
