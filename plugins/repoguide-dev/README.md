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

In a Claude Code session:

```
/plugin marketplace add DenMazuryk/RepoGuide
/plugin install repoguide-dev@repoguide
```

From the terminal, the second step is `claude plugin install repoguide-dev@repoguide`.
Working in a clone, `/plugin marketplace add ./` also works.

Check locally before publishing:

```bash
claude plugin validate ./plugins/repoguide-dev      # manifest, skills, commands, hooks
claude plugin validate .                            # .claude-plugin/marketplace.json
claude --plugin-dir ./plugins/repoguide-dev         # one session with the plugin, no install
```

Claude Code runs an installed **copy** (`~/.claude/plugins/cache/repoguide/repoguide-dev/<version>/`).
After changing files here, bump `version` in `.claude-plugin/plugin.json`, then run
`/plugin marketplace update repoguide` (and `/reload-plugins`).

Needs: Docker (Postgres on :5433), `uv`, `pnpm`, `python3`, and `gh` logged in for the PR step.

## Commands

| Command | What it does |
|---|---|
| `/repoguide-dev:new-migration <what> [--context <bc>]` | Next numbered Alembic migration in house style (id and `down_revision` picked for you), SQL from the conventions, then an up/down/up round trip with `\d <table>` |
| `/repoguide-dev:feature-scaffold <context> <Entity> [description]` | The whole vertical slice, layer by layer (see Skills) |
| `/repoguide-dev:feature-tests <context> [unit\|integration\|all\|full]` | The scoped check chain in one step |
| `/repoguide-dev:feature-ship [context] [slice]` | Preflight, gate, commits per layer, push plan, PR. User-only |

Examples:

```
/repoguide-dev:new-migration create notion_pages table --context sources
/repoguide-dev:feature-scaffold sources Repository connect a GitHub repo to a workspace (full_name, default_branch); list repos I connected
/repoguide-dev:feature-tests sources all
/repoguide-dev:feature-tests identity full
/repoguide-dev:feature-ship sources Repository
```

Sub-agent: `repoguide-dev:pattern-scout` (read-only) finds the closest existing slice and returns the files to
copy per layer, the next migration id, missing shared fixtures, bc-map drift and name collisions.
`/feature-scaffold` dispatches it in step 0; it can also be asked directly ("how did we do X before?").

## Skills

| Skill | Triggers (Claude loads it when you say…) | What's inside |
|---|---|---|
| `feature-scaffold` | "add <Entity> to <context>", "scaffold a slice / feature / entity", "new endpoint for <entity> with migration and tests", or one layer done "the house way" | `SKILL.md` (step 0 plan → layers 1–5 → gate); `conventions.md` (per-layer how-to; decisions live in `docs/bc-map.md`); `scripts/new_migration.py`, `scripts/migration_roundtrip.sh`; `templates/` for the shared `conftest.py`, the shape drift test (domain `*_MAX_LENGTH` = DB = Core Table) and one repository test suite for the fake and Postgres |
| `feature-tests` | "run the tests / lint / typecheck for <context>", after changing `backend/app/<context>/`, and as the pre-ship gate (`full`) | `scripts/check.sh <context> [scope]`: pytest, ruff check + format, import contracts, mypy, advisory mypy over tests; prints only failing logs; exit 0 = green |
| `feature-ship` | only when you type it (`disable-model-invocation`): commit, push, open a PR, "ship" a slice | `scripts/preflight.sh` (`BRANCH`, `DEFAULT`, `GH`, `PUSH`, `EXISTING_PR`), commit table per layer, PR body template |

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
