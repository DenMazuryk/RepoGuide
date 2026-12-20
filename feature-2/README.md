# Feature 2: Repository (sources), built with the plugin

A member connects a GitHub **Repository** to a workspace (`full_name`, `default_branch`) and lists the
repos they connected. A duplicate in the same workspace returns 409. It's the same vertical slice
DB → API → tests as feature 1, built with `plugins/repoguide-dev`.

The code stays in `backend/app/sources/` (see feature-1/README.md for why). This folder is the feature's index.

| | |
|---|---|
| PR | [#3](https://github.com/DenMazuryk/RepoGuide/pull/3), merged into `feat/repoguide-dev-plugin`; reaches `master` through the PR from `feat/sources-repository` |
| Time to green | ~5 min (16:50:17 → 16:55:21, 2026-12-20): **2× faster** than feature 1 |
| Prompts | 1 to green (`/repoguide-dev:feature-scaffold`), 4 to an open PR (2 plugin commands) |
| Check runs | 10 by the plugin, 7 by hand |
| Snags | 7 |
| Detailed log | [LOG.md](../LOG.md), stage 3 · summary: [CAPSTONE_LOG.md](../CAPSTONE_LOG.md) |

## Plugin steps used

| Step | Plugin part |
|---|---|
| Plan: closest slice, next migration id, cross-context risks | `pattern-scout` agent (in `/feature-scaffold` step 0) |
| Scaffold the migration (id, chain, house style) and prove downgrade | `new_migration.py`, `migration_roundtrip.sh` |
| Generate tests: shared fixtures, shape drift test, one suite for the fake and Postgres | `templates/*.tmpl` |
| Check every layer before the next, then the full gate | `feature-tests` → `check.sh` (9 runs) |
| Guard context boundaries on every edit | `check_boundaries.py` hook (22 runs) |
| Commits per layer, push plan, PR | `/feature-ship` → `preflight.sh` |

## Code

| Layer | Files |
|---|---|
| DB | `migrations/versions/20261220_1652_0003_create_repositories_table.py` |
| domain | `backend/app/sources/domain/repository.py`, `ports.py`, `errors.py` |
| infra/postgres | `backend/app/sources/infra/postgres/repository_repo.py` |
| app | `backend/app/sources/app/service.py` |
| API | `backend/app/sources/infra/http/handler.py`, `dto.py`, `backend/app/sources/module.py` (`POST /repositories`, `GET /repositories`) |
| shared | `backend/app/shared/db.py`, `http.py` (`get_connection`, `Connection`, `CurrentUserId`, `invalid_request`) |
| tests | `backend/tests/unit/test_sources_repository.py`, `test_sources_service.py`, `fakes.py`; `backend/tests/integration/conftest.py`, `test_sources_repository_repo.py`, `test_sources_repository_table.py`, `test_sources_repository_contract.py`, `test_sources_repositories_api.py` |

## Commits

`1e3f98c` shared · `b9d2d8d` identity refactor · `62fb08e` domain · `eee5eaa` migration ·
`6fc8132` Postgres adapter · `7987193` use cases · `0003605` endpoints · `68ade61`, `8e33ad7` plugin ·
`8984516` bc-map · `92475a3`, `1b7e501` LOG.md
