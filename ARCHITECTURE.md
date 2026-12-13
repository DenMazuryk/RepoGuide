# Architecture

> Mermaid renders natively on GitHub and in Obsidian (`mermaid-tools` plugin).
> Status: target architecture. No code exists yet; paths below are where code goes.

## Bounded Contexts

4 BCs, taken from [docs/domain/events.md](docs/domain/events.md):

- **Identity** — `User`, `Workspace`, `Member`. GitHub OAuth sign-in, teams, GitHub access tokens
- **Sources** — `Repository`, `NotionPage`, `WebhookDelivery`. Connecting repos and Notion pages, receiving GitHub push webhooks (default branch only)
- **Indexing** — `IndexJob`, `Chunk`, `IndexVersion`. Chunking, embeddings, storing vectors in pgvector
- **Knowledge** — `Conversation`, `Answer`, `OnboardingGuide`. RAG chat with file + line citations via the Claude API, onboarding guide generation

## BC Map

```mermaid
graph LR
    Identity["Identity Context<br/>(User, Workspace)"]
    Sources["Sources Context<br/>(Repository, NotionPage)"]
    Indexing["Indexing Context<br/>(IndexJob, Chunk, IndexVersion)"]
    Knowledge["Knowledge Context<br/>(Conversation, OnboardingGuide)"]
    GitHub(("GitHub webhook"))

    Identity -->|UserSignedUp event| Sources
    GitHub -->|push| Sources
    Sources -->|RepositoryConnected event| Indexing
    Sources -->|NotionPageImported event| Indexing
    Sources -->|CommitsPushed event| Indexing
    Indexing -->|IndexingFailed event| Sources
    Indexing -->|SourceIndexed event| Knowledge
```

## Integration patterns

| Pattern | Where we use it |
|---|---|
| **Domain Events (async)** | All cross-BC links go through `shared/events/bus.py` (in-memory pub/sub to start; can move to a Postgres-backed queue) |
| **Repository** | Protocol in `<bc>/domain/repository.py`, implementation in `<bc>/infra/postgres/` |
| **Hexagonal / Ports & Adapters** | Domain defines ports (`RepositoryRepo`, `GitHubClient`, `NotionClient`, `Embedder`, `VectorStore`, `LLMClient`); infra implements adapters |
| **Anti-Corruption Layer** | GitHub, Notion and Claude responses are mapped to domain types inside `<bc>/infra/<vendor>/`; vendor types never leave infra |
| **Shared Kernel** | `shared/errors.py`, `shared/http.py`, `shared/events/bus.py`, `shared/db.py` — cross-cutting only, no business logic |
| **Module pattern** | `<bc>/module.py` wires its own dependencies and returns a `Module` with its FastAPI router and event subscribers |

## Layout

```text
backend/app/
  main.py                 # FastAPI app, registers every module
  shared/                 # shared kernel
  identity/
    domain/               # entities, errors, ports (Protocols)
    app/                  # services / use cases
    infra/
      http/               # FastAPI router, Pydantic DTOs, error mapping
      postgres/           # repository implementations
      github/             # OAuth adapter
      events/             # subscriber.py
    module.py
  sources/  indexing/  knowledge/   # same shape
frontend/                 # Next.js
migrations/               # Alembic, one revision per BC change
```

## How to read this graph

- **An arrow labeled with an event** is async communication through the event bus. The publishing BC does not know its subscribers. A subscribing BC registers its handler in `<bc>/infra/events/subscriber.py`
- **Identity** only publishes. Sources listens to `UserSignedUp` to set up GitHub access for the workspace
- **Indexing** is the heavy, long-running BC. It reacts to every source change and reports back either `SourceIndexed` or `IndexingFailed`
- **Knowledge** is a sink BC for cross-BC events. `QuestionAsked`, `AnswerGenerated`, `AnswerRated` and `OnboardingGuideGenerated` stay inside it. Q&A and the Guide share one BC by decision (see [events.md](docs/domain/events.md#decisions))
- **Knowledge reads vectors** through its own `VectorStore` port. It never imports `indexing/` code; both read the same pgvector tables through their own adapters
- A direct cross-BC import (for example, `knowledge/app/service.py` importing `indexing/domain/chunk.py`) fails `make arch-test` (import-linter)

## How to add a new BC

1. Create `backend/app/<new_bc>/{domain,app,infra}/`
2. Add a node to the Mermaid graph above
3. Add event arrows to existing BCs (incoming and outgoing)
4. Add a line to the BC list at the top of this file
5. Add `backend/app/<new_bc>/module.py` with self-wiring
6. Register `<new_bc>` in `backend/app/main.py`
7. Add the new BC to the independence contract in `.importlinter`
8. Add `.claude/rules/<new_bc>.md` with scoped rules
9. Run `make arch-test`: it must pass
