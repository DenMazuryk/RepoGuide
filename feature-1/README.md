# Feature 1: Workspace (identity), built by hand

A member creates a **Workspace** and lists their own. Vertical slice DB → API → tests, built prompt by
prompt **without** the plugin. It produced the raw material for `plugins/repoguide-dev`.

The code stays where the architecture puts it (`backend/app/identity/`): moving it here would break the
import contracts in `backend/.importlinter`. This folder is the feature's index.

| | |
|---|---|
| PR | [#1](https://github.com/DenMazuryk/RepoGuide/pull/1), merged into `master` |
| Time to green | ~10 min (15:50 → 16:00, 2026-12-20) |
| Prompts | 10, all free |
| Manual check commands | 21 |
| Snags | 9 |
| Detailed log | [LOG.md](../LOG.md), stage 1 |

## Code

| Layer | Files |
|---|---|
| DB | `migrations/versions/20261220_1553_0002_create_workspaces_table.py` |
| domain | `backend/app/identity/domain/workspace.py`, `errors.py`, `repository.py` |
| infra/postgres | `backend/app/identity/infra/postgres/workspace_repo.py` |
| app | `backend/app/identity/app/service.py` |
| API | `backend/app/identity/infra/http/handler.py`, `dto.py`, `backend/app/identity/module.py` (`POST /workspaces`, `GET /workspaces`) |
| shared | `backend/app/shared/errors.py`, `http.py` (`UnauthorizedError` → 401) |
| tests | `backend/tests/unit/test_identity_workspace.py`, `test_identity_service.py`, `fakes.py`; `backend/tests/integration/test_identity_workspace_repo.py`, `test_identity_workspaces_api.py` |

## Commits

`2de8fb6` domain · `6d04e33` migration · `25d1038` Postgres adapter · `8e23d7d` use cases ·
`ce0a0bc` shared 401 · `bdfa730` endpoints · `c09d5c1`, `e5d0f78` LOG.md
