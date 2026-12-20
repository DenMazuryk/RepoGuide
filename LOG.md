# LOG — Workspace slice, built by hand (no plugin)

Goal: raw material for a plugin. Slice: `Workspace` entity in Identity (AC-2, partial), backend only, no UI.
Scope: domain + migration + repository + use cases + `POST/GET /workspaces` + unit/integration/API tests.

## Timing

| Mark | Time |
|---|---|
| First prompt | 2026-12-20 15:50 |
| First green `make test` (full slice) | 2026-12-20 16:00 |
| Total | ~10 min, 10 prompts; 0 failed runs, all green on the first try. The time is short because the agent wrote each layer in one pass. The real cost is in the snags and decisions below, not in debugging. |

## Prompts (verbatim)

| # | Time | Prompt | Repeat of |
|---|---|---|---|
| 1 | 15:50 | "Workspace, skip UI, LOG.md in repo root, I want to do that prompt by prompt to make raw material for plugin creation more useful" | — |
| 2 | 15:52 | "Add the Workspace domain entity, WorkspaceName rules and the WorkspaceRepository port in identity/domain, with unit tests." | — |
| 3 | 15:53 | "Run the unit tests, lint and typecheck for the identity domain." | — |
| 4 | 15:53 | "Add an Alembic migration for the workspaces table and apply it." | — |
| 5 | 15:55 | "Add the Postgres WorkspaceRepository adapter with integration tests" | Same shape as #2 ("Add X … with tests") |
| 6 | 15:56 | "Run the integration tests, lint and typecheck for identity." | #3 (only "unit" → "integration" changed) |
| 7 | 15:57 | "Add CreateWorkspace and ListWorkspaces use cases with unit tests" | Same shape as #2, #5 |
| 8 | 15:58 | "Run the unit tests, lint and typecheck for identity." | #3, #6 (3rd time) |
| 9 | 15:59 | "Add POST and GET /workspaces endpoints with API tests" | Same shape as #2, #5, #7 (4th time) |
| 10 | 16:00 | "Run make test, make lint and make typecheck" | #3, #6, #8 (4th check prompt; widened to the full repo) |
| 11 | 16:01 | "yes, commit as small conventional commits" | — |
| 12 | 16:01 | "push the branch and open a PR" | — |
| 13 | 16:01 | "try again, I'll approve the push" | #12 (retry) |
| 14 | 16:02 | `! git push -u origin feat/identity-workspaces` (run by the user) | #12 (manual workaround) |
| 15 | 16:02 | "yes, add the blockers to LOG.md and commit" | — |

## Manual checks

| # | Time | Command | Result | Note |
|---|---|---|---|---|
| 1 | 15:53 | `uv run pytest tests/unit/test_identity_workspace.py -q` | ✅ 10 passed | 8 test functions; the parametrized one counts 3 times |
| 2 | 15:53 | `uv run ruff check app/identity <test>` | ✅ | |
| 3 | 15:53 | `uv run ruff format --check app/identity <test>` | ✅ | |
| 4 | 15:53 | `uv run lint-imports` | ✅ 4/4 contracts kept | Domain stays free of frameworks |
| 5 | 15:53 | `uv run mypy` | ✅ 44 files | mypy covers `app/` only; tests are not type-checked |
| 6 | 15:54 | `make migrate` | ✅ 0001 → 0002 | Postgres was already running |
| 7 | 15:54 | `psql \d workspaces` | ✅ | Columns, primary key, owner_id index and CHECK constraint all as written |
| 8 | 15:54 | `alembic downgrade -1` then `upgrade head` | ✅ ends at `0002 (head)` | Downgrade and re-upgrade both work |
| 9 | 15:54 | `ruff check` / `format --check ../migrations` | ✅ | |
| 10 | 15:56 | `pytest` on the integration and unit identity tests | ✅ 14 passed (4 integration + 10 unit) | First green on the domain and Postgres layers |
| 11 | 15:56 | `ruff check` / `format --check app/identity tests` | ✅ | |
| 12 | 15:56 | `lint-imports` | ✅ 4/4 | |
| 13 | 15:56 | `mypy` | ✅ 45 files | |
| 14 | 15:56 | `psql SELECT count(*) FROM workspaces` | ✅ 0 rows | Confirms the rollback fixture leaves no test data |
| 15 | 15:58 | `pytest tests/unit -q` | ✅ 19 passed | 10 domain + 5 service + 4 existing |
| 16 | 15:58 | `ruff check` / `format --check app/identity tests` | ✅ | |
| 17 | 15:58 | `lint-imports` | ✅ 4/4 | |
| 18 | 15:58 | `mypy` | ✅ 46 files | `tests/unit/fakes.py` is not checked, so nothing verifies the fake matches the `WorkspaceRepository` Protocol |
| 19 | 16:00 | `make test` | ✅ backend 32 passed (5 integration repo/DB + 8 API + 19 unit), frontend 1 passed | Also re-runs `alembic upgrade head` (no-op) |
| 20 | 16:00 | `make lint` | ✅ exit 0: ruff, format (67 files), import-linter 4/4, eslint | `tail` cut off the ruff lines; I re-ran it to confirm the exit code |
| 21 | 16:00 | `make typecheck` | ✅ mypy 48 files, tsc clean | Also runs `uv sync` + `pnpm install` |

## Snags (errors, rollbacks, rework)

| # | Time | What broke | Cause | Fix |
|---|---|---|---|---|
| 1 | 15:52 | Naming drift: prompt says `WorkspaceRepository`, `docs/bc-map.md` says `WorkspaceRepo` | Prompt and doc disagree; no single source for port names | Kept prompt's `WorkspaceRepository`; bc-map not updated yet (open) |
| 2 | 15:53 | `alembic revision` template didn't match the repo style (`Union`, unused `sa` import, `'` quotes, "Upgrade schema." docstrings) | `migrations/script.py.mako` was never aligned with 0001 | Rewrote the file by hand in 0001's style; template left unchanged (open) |
| 3 | 15:53 | The rev id would have been random | Default `alembic revision` makes a hash id; the repo numbers revisions (`0001`) | Passed `--rev-id 0002` by hand, after checking the previous number |
| 4 | 15:57 | Naming drift again: bc-map says `app/service.py` with functions (`create_workspace`), the prompt says `CreateWorkspace` / `ListWorkspaces` use cases | Same root cause as #1 | Kept bc-map's file `service.py` and the prompt's class names (callable classes); bc-map not updated (open) |
| 5 | 15:59 | Route prefix conflict: `identity/module.py` scaffold used `prefix="/identity"` (→ `/identity/workspaces`), bc-map lists `/workspaces` | The scaffold and the docs disagree | Removed the prefix and followed bc-map. Other contexts still have prefixes (open: decide one rule) |
| 6 | 15:59 | There was no 401 error type for the missing or invalid stub user header | `app.shared.errors` had no `UnauthorizedError` | Added `UnauthorizedError` → 401 to `shared/errors.py` and `shared/http.py`. This touches shared code just to unblock one endpoint |
| 7 | 15:59 | A Pydantic body error (missing `name`) would return FastAPI's default `{"detail": [...]}`, not the `{"error": {code, message}}` the convention requires | `install_error_handlers` only handles `AppError`, not `RequestValidationError` | Not fixed; I avoided it by keeping the DTO as a plain `name: str` with no constraints, so the domain validates (open) |
| 8 | 16:01 | `git push` was denied twice, even after the user said they would approve | A permission rule denies `git push` automatically, with no approval prompt | The user pushed by hand with `! git push …` |
| 9 | 16:02 | `gh pr create` failed: `command not found: gh` | GitHub CLI not installed; AGENTS/harness assume `gh` | Wrote the PR body to a scratchpad file; the user opens the PR through the GitHub link (open) |

## Observations — automation candidates

- Step 2: before writing domain code I had to read `shared/errors.py`, `bc-map.md` Identity section and pytest config to find conventions. A plugin could preload "context conventions" (file layout, error base classes, test markers).
- Step 2: the file names (`workspace.py`, `errors.py`, `repository.py`) came from the bc-map structure block. A generator could scaffold them straight from that block.
- Step 2: nothing was run after writing the code (no checks asked yet). A plugin should run the unit tests right after it generates them.
- Step 3: "run tests + lint + typecheck" took 5 commands for one layer (pytest, ruff check, ruff format, lint-imports, mypy). This is a likely repeat prompt. Candidate: a single `check <bc>` command or a post-edit hook.
- Step 3: mypy `packages = ["app"]` skips `tests/`, so type errors in tests go unnoticed. Worth flagging in the plugin's check step.
- Step 4: making a migration is 4 manual steps: find the next number, run `alembic revision --rev-id`, rewrite the template, then upgrade, `\d` and a downgrade/upgrade round trip. Candidate: a `new-migration <slug>` command that picks the number, uses a correct template and runs the round-trip check.
- Step 4: the DB constraints (`varchar(80)`, CHECK on a blank name) restate the domain rules (`WORKSPACE_NAME_MAX_LENGTH`) by hand. A plugin could derive or cross-check them against the domain rules.
- Step 4: there is no FK on `owner_id` because `users` doesn't exist yet. The plugin should surface missing references like this instead of leaving them silent.
- Step 5: the Core `Table` in `workspace_repo.py` restates migration 0002 by hand (column names, `String(80)`). That is a third copy of the same schema facts (domain → SQL → Table), and drift is likely. Candidate: generate the Table from the migration, or add a test that compares it against `information_schema`.
- Step 5: I had to decide the transaction boundary (the adapter takes an `AsyncConnection`, the caller owns the transaction) and the test isolation (rollback fixture, `begin_nested` for the expected IntegrityError). Neither is written down in the repo, so the next context will have to decide again. Candidate: a shared `conn` fixture in `tests/integration/conftest.py` plus a rule in AGENTS.md.
- Step 5: the prompt "Add <layer> … with <tests>" repeats #2. A plugin could run this as one parameterised step per layer.
- Step 6: the check prompt was repeated (#3 → #6), and so was the same 5-command chain. Plus one manual check that no test rows were left behind. This is the strongest automation candidate so far.
- Step 7: the fake repo copies the Postgres ordering rule (`created_at, id`) by hand. If the two drift apart, unit tests stay green while prod behaves differently. Candidate: one contract test suite run against both the fake and the Postgres adapter.
- Step 7: I had to invent where fakes live (`tests/unit/fakes.py`) and how the clock is injected (`Clock = Callable[[], datetime]`). Neither is written down, so the next context will decide again. Candidate: plugin conventions for fakes and clocks.
- Step 7: the "Add <layer> with tests" prompt was used for the 3rd time (#2, #5, #7).
- Step 8: the check prompt was used a 3rd time (#3, #6, #8), each time with the same 5 commands and only the test path changed. Confirmed: a `check <bc>` command (or a post-edit hook) is the #1 automation target. Also, mypy should cover `tests/` so fakes are checked against their ports.
- Step 9: the 3rd transactional test fixture by hand (repo test `conn`, API test `api` with `dependency_overrides` + `begin_nested`). Same pattern, copy-pasted. Candidate: a shared `tests/integration/conftest.py` with `db_conn` and `api_client` fixtures, generated once per repo.
- Step 9: the endpoint layer needed decisions the docs don't cover: auth stub (`X-User-Id` header), route prefix, 401 mapping, per-request transaction, DTO vs domain validation. A plugin should ask these up front (or read them from a conventions file) instead of finding them mid-implementation.
- Step 9: the DTO repeats the domain entity's fields, and `from_domain` maps them by hand. That is the 4th copy of the Workspace shape (domain, SQL, Core Table, DTO).
- Step 10: the API tests were run for the first time at the final gate. Had they failed, the fault would have been hard to pin down (endpoint vs. wiring vs. shared error mapping). Since each "add" prompt is always followed by a "run" prompt, a plugin should merge them: generate a layer, then check it right away.
- Step 10: piping output through `tail` hid part of the `make lint` output, so I had to re-run it for the exit code. A plugin should check exit codes, not scrape text.
- Step 11–12: the shipping steps (branch, commits, push, PR) took 5 prompts and hit 2 environment blockers, more friction than the whole code slice. Candidate: a preflight at plugin start that checks `gh` is installed and logged in and that push is allowed, so blockers show up before the work, not after.
- Step 11: the commit split (one per layer, shared change on its own, docs last) followed the layer order exactly. That is easy to generate from the files each step touched.

## Summary — what to automate (ranked by repetition)

1. **Check chain** (4 prompts: #3, #6, #8, #10): pytest scoped to the context, then ruff check/format, lint-imports and mypy. Make it one command, or a post-edit hook.
2. **Add a layer with tests** (4 prompts: #2, #5, #7, #9): domain → postgres → app → http. Make it one parameterised generator that follows the bc-map file layout.
3. **Migration routine** (step 4): next rev id, a template in the repo's style, upgrade, `\d`, then a downgrade/upgrade round trip.
4. **Integration test fixtures** (3 hand copies): generate a shared conftest once.
5. **Shape duplication** (domain → SQL → Core Table → DTO, plus the fake's ordering rule): generate the copies, or add drift tests.
6. **Up-front decisions** (snags #1, #4–7): naming source, route prefix, auth stub, error format, transaction boundary. Ask once and record them in AGENTS.md or bc-map.
7. **Ship preflight** (snags #8–9): check `gh` is installed, logged in and allowed to push before starting; then branch, commit per layer and open the PR.

## Open items left by this slice

- bc-map: `WorkspaceRepo` vs `WorkspaceRepository`, and `service.py` functions vs use-case classes.
- `migrations/script.py.mako` still produces off-style files.
- Route prefixes are inconsistent across contexts (identity has none, the others use `/<bc>`).
- `RequestValidationError` is not mapped to `{"error": {...}}`.
- `owner_id` has no FK until `users` exists.
- mypy does not check `tests/`.


---

# Stage 3: second slice built with the plugin

Slice: `Repository` in **Sources**. A member connects a GitHub repo (record only: `full_name`,
`default_branch`, `workspace_id`, `connected_by`; no GitHub App call) and lists the repos they connected.
`POST /repositories`, `GET /repositories`. Same shape as the stage-1 Workspace slice, for comparison.
Plugin: `repoguide-dev` 0.1.0 (PR #2). Branch: `feat/sources-repository`.

Rules for this log:
- A plugin command (`/repoguide-dev:…`) counts as **one** prompt, whatever it runs inside.
- A "free prompt" is anything else the user types: corrections, follow-ups, "run X".
- Hook runs come from `.claude/logs/boundary-hook.jsonl` (exact), not from memory.

## Timing

| Mark | Time |
|---|---|
| First prompt | 2026-12-20 16:50 |
| First green `check.sh sources full` | 2026-12-20 16:55 |
| Total | ~5 min (16:50:17 → 16:55:21), 1 prompt + 1 answered question round |
| Stage 1 baseline | ~10 min, 10 prompts (to the first green `make test`) |

## Prompts (verbatim)

| # | Time | Prompt | Kind (plugin / free) | Why it was needed |
|---|---|---|---|---|
| 1 | 16:50 | `/repoguide-dev:feature-scaffold sources Repository connect a GitHub repo to a workspace (full_name, default_branch); list repos I connected.` | plugin | Start of the slice. The skill asked 3 up-front questions in one round (shared deps → move to `app.shared`; naming → follow bc-map; duplicates → 409). Answers to the skill's own question round are not counted as prompts |
| 2 | 16:56 | `/repoguide-dev:feature-ship sources Repository` | plugin | Commits, push, PR |
| 3 | 16:58 | `! git push -u origin feat/sources-repository` (run by the user) | free (shell) | `git push` is denied for Claude; the preflight said so up front, so it was planned, not a surprise |
| 4 | 16:58 | "add the push and PR URL to LOG.md and commit" | free | LOG.md was committed before the push, so the push and PR weren't in it |

## Checks (run by the plugin or by hand)

| # | Time | Command | Run by (plugin / hand) | Result | Note |
|---|---|---|---|---|---|
| 1 | 16:52 | `check.sh identity all` (after moving the dependencies to shared) | plugin | ❌ ruff E501 | long docstring in `shared/db.py` |
| 2 | 16:52 | `check.sh identity all` | plugin | ✅ 8/8 | identity still green on the shared dependencies |
| 3 | 16:52 | `check.sh sources unit` | plugin | ❌ ruff E501 | long docstring in `sources/domain/repository.py` |
| 4 | 16:52 | `check.sh sources unit` | plugin | ✅ 26 domain tests | |
| 5 | 16:53 | `new_migration.py` → 0003, then `migration_roundtrip.sh repositories` | plugin | ✅ up/down/up, `\d` shows the unique and CHECK indexes | id and chain picked automatically; no template rewrite needed (stage-1 snags #2–3 gone) |
| 6 | 16:53 | `check.sh sources integration` | plugin | ❌ 1 test + E501 | a test bug (ordering), see snag #3 |
| 7 | 16:53 | `check.sh sources integration` | plugin | ✅ | |
| 8 | 16:54 | `check.sh sources all` (layer 4) | plugin | ✅ | |
| 9 | 16:55 | `check.sh sources all` (layer 5) | plugin | ✅ | |
| 10 | 16:55 | `check.sh sources full` | plugin | ✅ make test, lint, typecheck | **green**; 95 backend tests |
| 11 | 16:52–16:55 | `ruff check --fix` + `ruff format` after writing or rendering files (5 times) | hand | ✅ | not part of check.sh, see backlog #6 |
| 12 | 16:55 | `pytest -q` (count only) | hand | ✅ 95 passed | |
| 13 | 16:56 | summarise `.claude/logs/boundary-hook.jsonl` | hand | 22 runs | |
| 14 | 16:57 | `preflight.sh` | plugin | ✅ `GH=ok`, `PUSH=denied` | both stage-1 ship blockers (#8–9) found before committing |
| 15 | 16:57 | `check.sh sources full` (ship gate) | plugin | ✅ | |
| 16 | 16:58 | `gh pr create --base feat/repoguide-dev-plugin` | plugin | ✅ [PR #3](https://github.com/DenMazuryk/RepoGuide/pull/3), 11 commits | stacked on PR #2; base chosen by hand (snag #7) |

## Hook

| Metric | Count |
|---|---|
| Runs (all Edit/Write/MultiEdit) | 22 |
| Checked (files under `backend/app/`) | 12 |
| Blocked | **0** |
| Writes that bypassed the hook (done through Bash) | 6: `shared/db.py`, the first edit of `shared/http.py`, `tests/integration/conftest.py`, the drift test, the contract test, and the migration via `new_migration.py` |

| # | Time | File | What it caught | How it was fixed |
|---|---|---|---|---|
| — | — | — | Nothing. The cross-context import (Sources → identity's `get_connection`) was avoided by design in step 0: the scout flagged it and the question round moved it to `app.shared`, so the hook had nothing to block | — |

## Snags (errors, rollbacks, rework)

| # | Time | What broke | Cause | Fix |
|---|---|---|---|---|
| 1 | 16:51 | Sources had no per-request connection or user dependency it could use | Both lived in `identity/infra/http/handler.py`; the stage-1 slice put them there and the plugin's conventions described them without saying where they live | Moved them to `app.shared.db` / `app.shared.http`; identity now imports them (user's choice in the question round) |
| 2 | 16:52–16:55 | ruff E501 four times (3 docstrings, 1 test line) | check.sh reports E501 but nothing fixes it first; ruff can't autofix docstrings | Shortened by hand each time |
| 3 | 16:53 | `test_transaction_stays_usable_after_a_duplicate` failed | My test expected insertion order; with equal `connected_at` the rule is order by `id` | Fixed the test's expectation, not the adapter |
| 4 | 16:54 | A malformed `workspace_id` would return FastAPI's `{"detail": ...}` | Stage-1 snag #7 came back: the "keep DTOs loose" workaround can't apply to a UUID field | Fixed for good: a `RequestValidationError` handler in `shared/http.py` → `invalid_request` (422) |
| 5 | 16:54 | The contract template didn't fit Sources | It hard-codes Workspace's shape: the port in `domain/repository.py`, `list_by_owner`, `create(name, …)` | 3 hand edits after rendering, plus 2 extra tests for the duplicate rule |
| 6 | 16:50 | Plugin edits under `plugins/` don't take effect | `/plugin install` copies to `~/.claude/plugins/cache/.../0.1.0`; the session runs the copy | No impact this run; noted for plugin development |
| 7 | 16:57 | The preflight suggested `master` as the PR base, but this branch is stacked on `feat/repoguide-dev-plugin` (PR #2) | `preflight.sh` reads only `origin/HEAD` | Used the stacked base by hand (`git merge-base --is-ancestor`) |

## Where the plugin did NOT help (written by hand): backlog for plugin v0.2

| # | What was done by hand | Why the plugin didn't cover it | Plugin change it suggests |
|---|---|---|---|
| 1 | Moved `get_connection` / `CurrentUserId` to `app.shared` | The conventions named them but the code kept them in identity | Done in code and bc-map; v0.2 step 0 should check that `app.shared.http` has them |
| 2 | Adapted the contract suite (port path, list method, factory) | The template is Workspace-shaped | Placeholders for the port module, list method and factory, or generate from the shape table |
| 3 | Uniqueness: DB index, SAVEPOINT + `IntegrityError` → `ConflictError`, the same rule in the fake, API 409 test | No pattern in the plugin for a unique rule | Recorded in bc-map ("Uniqueness"); add a template test and a conventions entry |
| 4 | `RequestValidationError` → `invalid_request` | Stage-1 open item; the plugin only had a workaround | Fixed in `shared/http.py`; conventions.md updated to drop the workaround |
| 5 | Rendering templates with `sed` and 6 placeholders | No render script | `render_template.py <tmpl> --context … --entity …` that also runs `ruff --fix` + `format`, and goes through Write so the hook sees it |
| 6 | `ruff check --fix` + `ruff format` 5 times, E501 by hand 4 times | check.sh only checks | Add a `fix` step to check.sh (autofix first, then check); keep docstrings ≤ 100 in the templates |
| 7 | Writes through Bash skip the hook (6 files) | The hook matches Edit/Write/MultiEdit only | Make the render script use Write, or also run a `lint-imports` pass on PostToolUse Bash (cheap: ~1 s) |
| 8 | No `RepositoryConnected` event | The question round had 3 slots; events weren't asked | Ask about events whenever bc-map lists the use case as publishing one |
| 9 | All of LOG.md | Measuring is outside the plugin | Optional: a `--log` mode that appends checks and timings to LOG.md |
| 10 | bc-map conventions and Sources' use case list updated by hand at the end | The skill says "add to bc-map" but has no step for it | A step-6 item: diff the conventions used against bc-map and propose edits |
| 11 | Picked the PR base for a stacked branch | `preflight.sh` assumes the default branch | Detect the nearest pushed ancestor branch with an open PR and suggest it as `BASE` |
| 12 | Split commits outside the layer table (identity refactor, plugin, `.gitignore`) and couldn't split one file's hunks (`shared/http.py` has 2 changes) | The commit table covers only the slice's own layers; `git add -p` is interactive | Add `refactor(<other ctx>)`, `chore(plugin)` rows; keep each shared change in its own step so it lands in its own commit |
| 13 | A follow-up commit just to record the push and PR in LOG.md | The skill commits docs before the push and PR exist | Commit LOG.md last, after the PR is open (or have the skill append the PR URL and make one final docs commit) |

## Stage 1 vs stage 3

| Metric | Stage 1 (by hand) | Stage 3 (plugin) |
|---|---|---|
| Time to green | ~10 min | **~5 min** |
| Prompts (total / free) | 10 / 10 | **1 / 0** to green (+1 question round inside the plugin); **4 / 2** to an open PR (2 plugin commands, the push, and this LOG follow-up) |
| Check runs | 21 by hand | 10 by the plugin (`check.sh` ×9, round trip ×1) + 7 by hand (ruff fix ×5, pytest count, hook log) |
| Snags | 9 | 7 (2 were stage-1 leftovers, now fixed for good: #1 shared deps, #4 error shape) |
| Hook blocks | n/a | 0 (the risky import was designed out in step 0) |
| Decisions re-made mid-flight | 5 (snags #1, #4–7) | 0; all 3 asked up front |

---

# Commit log

One row per commit that changes a feature's code (rule: AGENTS.md › Feature log).

| Time | Commit | Feature | What changed | Metric |
|---|---|---|---|---|
| 2026-12-20 15:58 | `2de8fb6`…`bdfa730` | feature-1 | Workspace slice, 6 commits (backfilled) | 32 backend tests passed |
| 2026-12-20 16:57 | `1e3f98c`…`0003605` | feature-2 | Repository slice, 7 commits (backfilled) | 95 backend tests passed |
| 2026-12-20 17:43 | `c07cf5d`…`b082486` | feature-2 | RepositoryConnected event published on connect | 97 backend tests passed |
