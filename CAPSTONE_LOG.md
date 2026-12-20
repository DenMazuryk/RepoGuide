# CAPSTONE_LOG

Summary of the capstone: feature 1 built by hand, the plugin built from what that took, feature 2 built with
the plugin. Detail (every prompt verbatim, every check, every snag): [LOG.md](LOG.md).

## Definition of Done

| Item | Status | Evidence |
|---|---|---|
| F1 vertical slice end-to-end (DB → API → tests), committed | ✅ | [feature-1/](feature-1/README.md), PR #1 merged into `master` |
| F2 the same slice end-to-end | ✅ | [feature-2/](feature-2/README.md), PR #3 (merged into the plugin branch) |
| Plugin used in ≥3 key steps of F2 | ✅ | 6 steps, see "Plugin in F2" below |
| F2 clearly faster than F1 (≥2×) | ✅ | 10 → 5 min, see "F1 vs F2" |
| A hook caught something, recorded here | see "Hook firings" | |
| Plugin published on GitHub (public) | ✅ once the PR to `master` merges | public repo `DenMazuryk/RepoGuide`, `plugins/repoguide-dev`. PRs #2 and #3 were stacked and merged into their base branches, not `master`; the PR from `feat/sources-repository` to `master` brings in the plugin and F2 |
| Plugin README: Purpose / Install / Commands / Skills / Hooks | ✅ | [plugins/repoguide-dev/README.md](plugins/repoguide-dev/README.md) |

## F1 vs F2

| Metric | F1: Workspace, by hand | F2: Repository, with the plugin |
|---|---|---|
| Time, first prompt → green | ~10 min (15:50 → 16:00) | **~5 min** (16:50:17 → 16:55:21): **2×** |
| Prompts to green (total / free) | 10 / 10 | **1 / 0** (+1 question round inside the skill) |
| Prompts to an open PR | 15 | 4 (2 plugin commands) |
| Check runs | 21, all by hand | 10 by the plugin, 7 by hand |
| Snags | 9 | 7 (2 were F1 leftovers, now fixed for good) |
| Decisions made mid-flight | 5 | 0: all 3 asked up front |
| Scope | 1 entity, 2 endpoints, 27 tests | 1 entity, 2 endpoints, a uniqueness rule (409), shared-dependency refactor, 63 more tests |

Both times are short because the agent writes each layer in one pass. The gain is in prompts, hand-run
checks and decisions made mid-flight, not only minutes. F2 also did more (a uniqueness rule, a shared refactor).

## Plugin in F2

| # | F2 step | Plugin part |
|---|---|---|
| 1 | Plan: closest slice, next migration id, the cross-context risk (Sources needing identity's dependencies) | `pattern-scout` agent |
| 2 | Scaffold the migration: id `0003`, chained to `0002`, house style; round trip up/down/up | `new_migration.py`, `migration_roundtrip.sh` |
| 3 | Generate tests: shared `conftest.py`, shape drift test, one suite for the fake and Postgres | `feature-scaffold` templates |
| 4 | Check each layer before the next (9 runs), then the full gate | `feature-tests` / `check.sh` |
| 5 | Context-boundary check on every edit | `check_boundaries.py` hook (22 runs, 12 checked) |
| 6 | Preflight (found the denied push and the `gh` state up front), commits per layer, PR | `/feature-ship`, `preflight.sh` |

## Hook firings

Counted from the hooks' own run logs (`.claude/logs/*.jsonl`), not from memory. Tests of the hooks are
listed separately and do not count as catches.

| When | Hook | What happened | Outcome |
|---|---|---|---|
| F2, 16:50–16:55 | `check_boundaries.py` | 22 runs, 12 checked files under `backend/app/`, **0 blocks**. The one risky import (Sources → identity's `get_connection`) was designed out in step 0, so there was nothing to block | no catch |

| 17:20–17:22 | `commit_gate.py` 0.2.0 | Did **not** fire on 7 commits: the commands were multi-line, and the pattern only matched `git commit` at the start of the string or after `;&\|(`. The commits were docs, plugin and scripts only, so a working gate would have passed them | gap in the hook, not a catch; fixed in 0.3.1 (`re.MULTILINE`, leading whitespace) |

Hook tests (not catches): the boundary hook against 12 crafted payloads (6 blocked, 6 allowed), and the commit
gate against a deliberately broken file (blocked in 4.2 s on ruff) and a docs-only commit (passed).

The commit gate (`commit_gate.py`, plugin 0.2.0) was added after F2 because F2 had 4 lint failures that a
commit could have slipped past. Real firings from now on are appended to this table.

## Commit log

See [LOG.md](LOG.md) › "Commit log" (one line per feature commit, per the rule in AGENTS.md).

## Module deliverables

| # | Deliverable | Status | Where |
|---|---|---|---|
| 1 | Public plugin repo: 1 command, 1 skill, 1 hook, +1 more | ✅ | `DenMazuryk/RepoGuide` › `plugins/repoguide-dev`: command `/new-migration`; skills `feature-scaffold`, `feature-tests`, `feature-ship`; hooks `check_boundaries.py`, `commit_gate.py`; agent `pattern-scout`; `LICENSE` (MIT); root `.claude-plugin/marketplace.json` |
| 2 | README in 5 sections | ✅ | Purpose / Install / Commands / Skills / Hooks in `plugins/repoguide-dev/README.md` |
| 3 | SDK script: release notes pipeline | ✅ | `scripts/release-notes/` (Python, `claude-agent-sdk`) + `.github/workflows/release-notes.yml`. First run on `v0.1.0..HEAD`: 25 commits, 3 turns out of 8, schema pass, coverage 25/25, the patch applies in a separate worktree |
| 4 | F1 by hand, F2 with the plugin, LOG.md | ✅ | `feature-1/`, `feature-2/`, PRs #1 and #3 (#3's description names the plugin and its commands), [LOG.md](LOG.md) |
