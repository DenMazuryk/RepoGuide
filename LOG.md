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

