# Architecture

Short version, imported into every agent session. Full map: [docs/architecture-map.md](docs/architecture-map.md).
Contexts, glossary and per-file structure: [docs/bc-map.md](docs/bc-map.md). Decisions: [docs/adr/](docs/adr/).

## Style

Modular monolith: one FastAPI backend made of 4 hexagonal bounded contexts, plus a Next.js frontend
and one PostgreSQL + pgvector database ([ADR 0002](docs/adr/0002-hexagonal-modular-monolith.md)).

| Context | Folder | Owns |
|---|---|---|
| Identity | `backend/app/identity/` | GitHub sign-in, users, workspaces |
| Sources | `backend/app/sources/` | Connected repos, Notion pages, push webhooks |
| Indexing | `backend/app/indexing/` | Chunks, embeddings, index versions (no HTTP API) |
| Knowledge | `backend/app/knowledge/` | RAG chat with citations, onboarding guide |

```mermaid
graph LR
    Identity -->|UserSignedUp| Sources
    Sources -->|RepositoryConnected / NotionPageImported / CommitsPushed| Indexing
    Indexing -->|IndexingFailed| Sources
    Indexing -->|SourceIndexed| Knowledge
```

## Dependency rule

Inside a context, imports point inward only: `infra -> app -> domain`.

- `domain/` imports stdlib and `app.shared.errors` only. No FastAPI, Pydantic, SQLAlchemy, HTTP clients.
- `app/` imports its own `domain/` and `app.shared`.
- `infra/` imports its own `app/`, `domain/`, `app.shared` and vendor SDKs.
- `module.py` wires the context and may import anything inside it.
- A context never imports another context. Cross-context data travels only in events on `app.shared.events.bus`.
- `app.shared` never imports a context.

`make lint` (import-linter, `backend/.importlinter`) fails on any violation.

## Where logic lives

| Kind of code | Place |
|---|---|
| Entities, value objects, rules, ports (`Protocol`) | `<bc>/domain/` |
| Use cases, orchestration, event handling logic | `<bc>/app/` |
| FastAPI routers, Pydantic DTOs, error -> HTTP mapping | `<bc>/infra/http/` |
| SQL repositories, pgvector queries | `<bc>/infra/postgres/` |
| GitHub, Notion, Claude, embeddings adapters | `<bc>/infra/<vendor>/` |
| Event subscriptions | `<bc>/infra/events/subscriber.py` |
| Errors, event bus, DB engine, settings, `Module` type | `backend/app/shared/` |
| Schema changes | `migrations/versions/` (Alembic, raw SQL) |
| Screens and UI | `frontend/app/` |

## Adding a bounded context

Update `docs/bc-map.md` and this file first, then add `backend/app/<bc>/{domain,app,infra}/`, `module.py`
and `README.md`, register it in `backend/app/main.py`, and add it to every contract in `backend/.importlinter`.
