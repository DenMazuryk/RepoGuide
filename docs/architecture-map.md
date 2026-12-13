---
status: current
mode: greenfield-bootstrap
updated_at: "2026-12-13"
reflects_commit: "9879ae9"
---

# Architecture map — RepoGuide

> **Target foundation** (greenfield): no application code exists yet. This map fixes the baseline that
> `/sdlc:implement-tasks _scaffold` builds and every feature then follows. Read by write-prd /
> architecture-design / generate-data-model / implement-tasks.
> Sources: [README.md](../README.md) (product), [docs/bc-map.md](bc-map.md) (contexts + structure),
> [AGENTS.md](../AGENTS.md) (stack, commands, conventions), [ARCHITECTURE.md](../ARCHITECTURE.md).
> Those authored docs are authoritative; this map reconciles with them and never replaces them.

## Stack

- Language / runtime: Python 3.12 backend, TypeScript frontend (`AGENTS.md` §Stack)
- Frameworks: FastAPI + Pydantic v2, SQLAlchemy Core / asyncpg; Next.js App Router (`AGENTS.md` §Stack)
- Datastore: PostgreSQL 16 + pgvector, Alembic migrations ([ADR 0003](adr/0003-postgres-pgvector-single-store.md))
- LLM: Claude API (Anthropic SDK) behind the `LLMClient` port
- Package managers: uv (backend), pnpm (frontend)
- Build / test / lint (target, `AGENTS.md` §Commands):
  - `make test` → pytest + vitest
  - `make lint` → ruff check + ruff format --check + eslint
  - `make typecheck` → mypy + tsc --noEmit
  - `make arch-test` → import-linter
  - `make migrate` → alembic upgrade head
- CI: GitHub Actions running lint, typecheck, test, arch-test (scaffold task S7)
- Deploy: Railway or Fly.io (open; not needed for the scaffold)

## C4 — target baseline

```mermaid
C4Container
    title RepoGuide containers (target baseline)
    Person(dev, "Developer", "New team member asking about the codebase")
    System_Ext(github, "GitHub", "OAuth, repo contents, push webhooks")
    System_Ext(notion, "Notion", "Docs pages imported as context")
    System_Ext(claude, "Claude API", "Answers and guide generation")
    System_Ext(embed, "Embeddings API", "Vectors for chunks")
    Container(web, "Web app", "Next.js", "Chat, repo setup, onboarding guide UI")
    Container(api, "Backend", "Python, FastAPI", "Modular monolith: identity, sources, indexing, knowledge")
    ContainerDb(db, "Database", "PostgreSQL 16 + pgvector", "Users, sources, chunks, vectors, conversations, guides")
    Rel(dev, web, "Uses", "HTTPS")
    Rel(web, api, "Calls", "JSON over HTTPS")
    Rel(github, api, "Push webhooks", "HTTPS")
    Rel(api, github, "OAuth and file fetch", "HTTPS")
    Rel(api, notion, "Fetches pages", "HTTPS")
    Rel(api, claude, "RAG prompts", "HTTPS")
    Rel(api, embed, "Embeds chunks", "HTTPS")
    Rel(api, db, "Reads and writes", "SQL")
```

## Module inventory

All four BCs live in one backend process and share the hexagonal shape from
[docs/bc-map.md §Layer rules](bc-map.md#layer-rules-every-bc). See [ADR 0002](adr/0002-hexagonal-modular-monolith.md).

| Module | Path | Layers | Wired at | Responsibility |
|---|---|---|---|---|
| shared | `backend/app/shared/` | kernel only | imported by BCs | errors, event bus, DB session, HTTP helpers, settings |
| identity | `backend/app/identity/` | domain/app/infra + module.py | `backend/app/main.py` | GitHub OAuth, users, workspaces (`bc-map.md` §Identity) |
| sources | `backend/app/sources/` | domain/app/infra + module.py | `backend/app/main.py` | repos, Notion pages, GitHub webhooks (`bc-map.md` §Sources) |
| indexing | `backend/app/indexing/` | domain/app/infra + module.py (no `infra/http/`) | `backend/app/main.py` | chunking, embeddings, index versions (`bc-map.md` §Indexing) |
| knowledge | `backend/app/knowledge/` | domain/app/infra + module.py | `backend/app/main.py` | RAG chat, citations, onboarding guide (`bc-map.md` §Knowledge) |
| web | `frontend/` | Next.js app | — | UI for all BCs over the backend API |

## Conventions (the rules a new feature must match)

Cited from the skeleton code and the authored docs.

- **Module wiring / registration:** each `<bc>/module.py` wires its adapters and returns a `Module` (router + subscribers); `main.py` registers every module — `backend/app/shared/module.py:11`, `backend/app/main.py:14`
- **Layering:** `domain/` imports only stdlib + `shared/errors.py`; ports are `typing.Protocol` in `domain/`; adapters in `infra/<vendor>/` — `backend/.importlinter:14`, `backend/.importlinter:27`, `docs/bc-map.md:28`
- **Inter-module communication:** no BC imports another BC; cross-BC links only through events on `shared/events/bus.py` (in-memory to start) — `backend/app/shared/events/bus.py:20`, `backend/.importlinter:5`
- **Events:** past-tense names, frozen dataclasses subclassing `Event` — `backend/app/shared/events/bus.py:13`
- **Anti-corruption layer:** GitHub, Notion, Anthropic types never leave `infra/<vendor>/` — `AGENTS.md` §Dependency rule
- **Error handling:** domain errors subclass a base in `shared/errors.py`; `infra/http/` maps them to HTTP status codes — `backend/app/shared/errors.py:4`, `backend/app/shared/http.py:29`
- **IDs:** UUIDs generated in the app, not by the DB — `AGENTS.md` §Code conventions
- **Persistence / DB access:** repository Protocol in `<bc>/domain/`, SQL implementation in `<bc>/infra/postgres/` — `ARCHITECTURE.md` §Where logic lives
- **Migrations:** Alembic, one revision per change, never edit an applied one; files in `migrations/` — `migrations/versions/20261213_0000_0001_enable_pgvector.py:18`
- **Tests:** unit tests for `domain/` + `app/` with fake adapters; integration tests for `infra/postgres/` against a real Postgres — `backend/tests/unit/test_smoke.py:6`, `backend/tests/integration/test_database.py:9`
- **Architecture tests:** import-linter enforces BC independence, layer order, a pure domain and a context-free shared kernel (`make lint`) — `backend/.importlinter:5`
- **Product rules:** reindex only the default branch; every Knowledge answer carries a citation or says it found nothing (`SPEC.md` AC-6, AC-11, AC-12)
- **UI / styling:** not decided yet — see §Frontend

## Datastores

| Store | Engine | Accessed via | Notes |
|---|---|---|---|
| Main DB | PostgreSQL 16 + pgvector | each BC's `infra/postgres/` adapters | One database. Tables are owned by one BC each; Knowledge reads Indexing's vector table read-only through its own `VectorStore` adapter |

## Frontend / UI foundation

Planned Next.js app in `frontend/` (App Router, TypeScript, pnpm, ESLint, Vitest). **No design system,
tokens, styling approach or components are chosen yet.** Run `/sdlc:design-system` before the first UI
feature so `ui` tasks compose one system instead of inventing their own.

- Component library / design system: UNKNOWN (not chosen)
- Design tokens: UNKNOWN
- Styling approach: UNKNOWN
- Shared primitives: none yet
- State / data-fetching: UNKNOWN
- Closest UI precedent: none yet (the scaffold adds one smoke page)

## Where things live / closest precedents

- A new backend feature → inside its BC under `backend/app/<bc>/`, following the file list in `docs/bc-map.md` for that BC. No feature precedent exists yet; the scaffold's empty modules are the template.
- A new cross-BC reaction → publish an event in the source BC, subscribe in `<bc>/infra/events/subscriber.py` of the listener.
- A new external service → a port in `<bc>/domain/ports.py` + an adapter in `<bc>/infra/<vendor>/`.
- A new screen → `frontend/app/`, after `/sdlc:design-system` sets the UI canon.

## Constraints & known tech-debt

- No new bounded context without updating `ARCHITECTURE.md` and `docs/bc-map.md` first — `AGENTS.md`
- The in-memory event bus loses events on restart and runs indexing in-process. Long indexing jobs will need a durable queue (Postgres-backed) — `backend/app/shared/events/bus.py:1`
- Deploy target (Railway vs Fly.io) is still open
- Secrets (`.env*`, `secrets/`) are denied to agents by `.claude/settings.json`; new keys go in `.env.example`

## Reconciliation with the authored architecture doc

`ARCHITECTURE.md`, `docs/bc-map.md` and `AGENTS.md` are the authored sources; this map adds no contexts
and changes no rules. Additions made here, not in the authored docs:
- uv and pnpm as package managers, and GitHub Actions as CI (defaults; `AGENTS.md` names the commands but not these tools)
- the `shared/` settings module and the C4 view
