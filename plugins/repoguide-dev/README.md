# repoguide-dev

## Purpose

RepoGuide's own Claude Code plugin. It turns what had to be repeated by hand while building the first
vertical slice (identity/Workspace, see [LOG.md](../../LOG.md) stage 1) into commands, a sub-agent and hooks:
scaffold a bounded-context slice layer by layer (DB → API → tests), run the scoped check chain in one
step, ship it as per-layer commits plus a PR, and stop bad imports and red commits before they land.

The second slice (sources/Repository) was built with it in about half the time, with 1 prompt instead of 10
([CAPSTONE_LOG.md](../../CAPSTONE_LOG.md)). It is project-specific: it knows RepoGuide's 4 contexts,
its hexagonal layers, `backend/.importlinter`, the Makefile and the conventions in `docs/bc-map.md`.
No MCP server: building a slice never needed a trip to an outside service.

## Install

The plugin lives in this repo (`plugins/repoguide-dev`), listed by the local marketplace in
`.claude-plugin/marketplace.json`. From the repo root, in Claude Code:

```
/plugin marketplace add ./
/plugin install repoguide-dev@repoguide
```

From GitHub instead of a clone: `/plugin marketplace add DenMazuryk/RepoGuide`, then the same install.
For one session without installing: `claude --plugin-dir plugins/repoguide-dev`.

Claude Code runs an installed **copy** (`~/.claude/plugins/cache/repoguide/repoguide-dev/<version>/`).
After changing files here, bump `version` in `.claude-plugin/plugin.json`, then run
`/plugin marketplace update repoguide` and `/plugin update repoguide-dev@repoguide`.

Needs: Docker (Postgres on :5433), `uv`, `pnpm`, `python3`, and `gh` logged in for the PR step.

## Commands

The skills are invoked as slash commands. Arguments in `<>` are required.

| Command | What it does | Replaces (LOG.md stage 1) |
|---|---|---|
| `/repoguide-dev:feature-scaffold <context> <Entity> [description]` | Plans the slice (scout, shape table, ≤3 up-front questions), then builds domain → migration → Postgres → use cases → HTTP, each layer with tests and a green check before the next, then the full gate | prompts #2, #5, #7, #9, the migration routine, mid-flight decisions |
| `/repoguide-dev:feature-tests <context> [unit\|integration\|all\|full]` | Scoped check chain: pytest, ruff check + format, import contracts, mypy, advisory mypy over tests; a per-step table decided on exit codes | prompts #3, #6, #8, #10 |
| `/repoguide-dev:feature-ship [context] [slice]` | Preflight (branch, `gh`, denied push, open PR), full gate, one Conventional Commit per layer, push (by the user when settings deny it), PR with summary and test plan. User-only | prompts #11–#15, snags #8–#9 |

Sub-agent: `repoguide-dev:pattern-scout` (read-only) finds the closest existing slice and returns the files to
copy per layer, the next migration id, missing shared fixtures, bc-map drift and name collisions.
`/feature-scaffold` dispatches it in step 0.

## Skills

| Skill | Files | Notes |
|---|---|---|
| `feature-scaffold` | `SKILL.md`; `conventions.md` (per-layer how-to; the decisions live in `docs/bc-map.md` › Code conventions); `scripts/new_migration.py` (next numbered migration in house style); `scripts/migration_roundtrip.sh` (up, down, up, `\d`); `templates/conftest_integration.py.tmpl` (shared `db_conn`, `make_api_client`); `templates/test_table_matches_db.py.tmpl` (domain `*_MAX_LENGTH` = DB = Core Table); `templates/test_repository_contract.py.tmpl` (one suite for the fake and Postgres) | Placeholders: `__CONTEXT__`, `__ENTITY__`, `__ENTITY_MODULE__`, `__ENTITY_UPPER__`, `__MODULE__`, `__TABLE__` |
| `feature-tests` | `SKILL.md`; `scripts/check.sh <context> [scope]` | Prints only the failing logs; exit 0 = green, 64 = bad arguments |
| `feature-ship` | `SKILL.md`; `scripts/preflight.sh` | Prints `BRANCH`, `DEFAULT`, `DIRTY`, `GH`, `PUSH`, `EXISTING_PR` |

## Hooks

Both are `PreToolUse` hooks (`hooks/hooks.json`). Exit 2 blocks the tool call and returns the reason to
Claude. Every run is appended to `.claude/logs/*.jsonl` in the project (gitignored), so firings can be counted.

| Hook | Fires on | Blocks when | Log |
|---|---|---|---|
| `check_boundaries.py` | `Edit`, `Write`, `MultiEdit` | the written text imports another context, a domain imports a framework or its own `app/`/`infra/`, `app/` imports its own `infra/`, or `app.shared` imports a context (mirrors `backend/.importlinter`) | `boundary-hook.jsonl` |
| `commit_gate.py` | `Bash` running `git commit` | `check.sh` is red for the uncommitted backend changes: `<context> all` for one context, `full` for shared code, migrations or several contexts. Docs and plugin-only commits pass without a check | `commit-gate.jsonl` |

Known gap: files written through Bash (`sed`, heredocs) skip the boundary hook. `make lint` (import-linter)
still catches them, and the commit gate runs it before every backend commit.

Keep in sync: `check_boundaries.py` mirrors `backend/.importlinter`, so update both when a context or contract
changes. Decisions live in `docs/bc-map.md`; `conventions.md` only adds the per-layer how-to.
