---
name: feature-scaffold
description: Build a new entity slice in one RepoGuide bounded context end to end, layer by layer, with tests — domain (entity, value objects, Repository port) → numbered migration with round-trip → Postgres adapter + drift test → use cases with fakes → FastAPI endpoints + module wiring + API tests — checking each layer before the next. Use when asked to "add <Entity> to <context>", "scaffold a slice/feature/entity", "new endpoint for <entity> with migration and tests", or to do one of those layers the house way.
argument-hint: "<context> <Entity> [fields/endpoints in words]"
---

# /feature-scaffold — one slice, layer by layer, the house way

This replaces the four hand-typed "Add <layer> … with tests" prompts (LOG.md #2, #5, #7, #9) and the
"Run the checks" prompt that followed each one. Every layer is written **and** checked before moving on.

Before writing code, read `docs/bc-map.md`, section "Code conventions (every BC)" (the decisions the Workspace
slice had to make mid-flight), then `conventions.md` next to this file (the how-to per layer). Follow them;
don't re-decide. If a slice needs a new convention, add it to bc-map, not only to your code.

## Step 0 — plan (no code yet)

1. **Scout.** Dispatch the `pattern-scout` agent (from this plugin) with the context, the entity and the
   user's description. Use its report (files to copy per layer, next migration id, shared fixtures
   present or not, bc-map drift) as the template. Don't read the whole codebase yourself.
2. **Glossary.** The entity name must be a glossary term in `docs/bc-map.md` for that context. If it
   isn't, stop and ask whether to add it to bc-map first. Don't invent synonyms (AGENTS.md).
3. **Shape table.** Write down one table, used as the single source for every copy of the shape
   (domain → SQL → Core Table → DTO → fake):

   | field | domain type | rule | SQL | nullable | in DTO |
   |---|---|---|---|---|---|

4. **Up-front questions.** Ask the user (one `AskUserQuestion`, at most 3 questions) only what
   `conventions.md` and the request leave open, typically:
   - Which endpoints (create / list / get / update / delete) and who may see them (owner only? workspace members?)
   - References to tables that don't exist yet: accept no FK for now, or build the target first?
   - Does it publish an event? (only if another context needs it)
5. Show the user the plan (shape table + files per layer, in a few lines) and continue. Don't wait for a
   "go" unless they asked for one.

## Steps 1–5 — layers

After each layer, run the `feature-tests` skill's script and get it green before starting the next layer:
`bash <plugin>/skills/feature-tests/scripts/check.sh <context> <scope>`, where `<plugin>` is two
directories above this skill's base directory.

| # | Layer | Write | Check scope |
|---|---|---|---|
| 1 | domain | `domain/<entity>.py` (entity + value objects + limit constants), `domain/errors.py`, `domain/repository.py` (`<Entity>Repository` Protocol); unit tests `tests/unit/test_<context>_<entity>.py` | `unit` |
| 2 | migration | `python3 <this skill>/scripts/new_migration.py "create <table> table" --context <context>`, fill in the SQL (constraints from the shape table), then `bash <this skill>/scripts/migration_roundtrip.sh <table>` | roundtrip output |
| 3 | postgres | `infra/postgres/<entity>_repo.py` (Table + adapter); if `tests/integration/conftest.py` lacks `db_conn`/`make_api_client`, create it from `templates/conftest_integration.py.tmpl`; adapter tests `tests/integration/test_<context>_<entity>_repo.py`; shape drift test from `templates/test_table_matches_db.py.tmpl` | `integration` |
| 4 | app | use cases in `app/service.py`; fake in `tests/unit/fakes.py`; `tests/unit/test_<context>_service.py`; shared repository test suite from `templates/test_repository_contract.py.tmpl` → `tests/integration/test_<context>_<entity>_repository_contract.py` (adapt `make()` to the entity's `create`, add a test per extra port method) | `all` |
| 5 | http | `infra/http/dto.py`, `infra/http/handler.py`, wire the router in `module.py` (drop the `/<context>` prefix); API tests `tests/integration/test_<context>_<entities>_api.py` with `make_api_client(get_connection)` | `all` |

Templates: fill in the placeholders `__CONTEXT__` (identity), `__ENTITY__` (Workspace), `__ENTITY_MODULE__`
(workspace), `__ENTITY_UPPER__` (WORKSPACE), `__MODULE__` (workspace_repo) and `__TABLE__` (workspaces).
Replace the longer placeholders first, then run `uv run ruff check --fix` and `uv run ruff format` on the new files,
because the import order depends on the names.

Notes:
- The boundary hook in this plugin blocks cross-context or wrong-layer imports as you write. If it
  blocks you, fix the design (port + adapter, or an event); never route around it.
- If a layer needs a change in `app.shared` (as `UnauthorizedError` did), make it a separate, minimal
  change and call it out. It affects every context.
- If the user asked for only some layers, do only those, still with tests and their check.

## Step 6 — gate and report

1. Run `check.sh <context> full` (`make test` + `make lint` + `make typecheck`). It must be green
   before you say the slice is done.
2. Report in this order: the files per layer; the final check table; then **Open items**: missing FKs,
   conventions you added to bc-map, bc-map drift (from the scout or anything you hit), stubs (`X-User-Id`), and anything in
   `conventions.md` you had to break and why.
3. Suggest `/feature-ship` as the next step. Don't commit unless the user asks.
