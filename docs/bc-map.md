# BC Map

Bounded contexts of RepoGuide: what each owns, its terms, its internal structure and its events.
Derived from [ARCHITECTURE.md](../ARCHITECTURE.md) and [domain/events.md](domain/events.md). Do not add a context here without adding it there first.

## Overview

| BC | Owns | Publishes | Listens to |
|---|---|---|---|
| **Identity** | Users, workspaces, GitHub access | `UserSignedUp` | — |
| **Sources** | Connected repos, Notion pages, webhooks | `RepositoryConnected`, `NotionPageImported`, `CommitsPushed` | `UserSignedUp`, `IndexingFailed` |
| **Indexing** | Chunks, embeddings, index versions | `IndexingStarted`, `SourceIndexed`, `IndexingFailed` | `RepositoryConnected`, `NotionPageImported`, `CommitsPushed` |
| **Knowledge** | Chat, answers, citations, onboarding guide | `QuestionAsked`, `AnswerGenerated`, `AnswerRated`, `OnboardingGuideGenerated` (internal only) | `SourceIndexed` |

```mermaid
graph LR
    Identity["Identity"]
    Sources["Sources"]
    Indexing["Indexing"]
    Knowledge["Knowledge"]

    Identity -->|UserSignedUp| Sources
    Sources -->|RepositoryConnected<br/>NotionPageImported<br/>CommitsPushed| Indexing
    Indexing -->|IndexingFailed| Sources
    Indexing -->|SourceIndexed| Knowledge
```

## Layer rules (every BC)

All BCs use the same hexagonal shape: `backend/app/<bc>/{domain,app,infra}/` + `module.py`.

| Layer | Contains | May import |
|---|---|---|
| `domain/` | Entities, value objects, domain errors, ports (`Protocol`) | stdlib, `shared/errors.py` |
| `app/` | Services / use cases, event handlers' logic | own `domain/`, `shared/` |
| `infra/http/` | FastAPI router, Pydantic DTOs, error → HTTP mapping | own `app/`, `domain/`, `shared/` |
| `infra/postgres/` | Repository implementations (SQL, pgvector) | own `domain/`, `shared/db.py` |
| `infra/<vendor>/` | Adapters for GitHub, Notion, Claude, embeddings (ACL) | own `domain/`, vendor SDK |
| `infra/events/` | `subscriber.py`: maps bus events to `app/` calls | own `app/`, `shared/events/` |
| `module.py` | Wires adapters into services, returns router + subscribers | everything inside the BC |

- No BC imports another BC's code. Cross-BC data travels only in event payloads.
- Vendor types never leave `infra/<vendor>/`.

## Code conventions (every BC)

Decided while building identity/Workspace, the first slice (see [LOG.md](../LOG.md), snags #1 and #4–7).
The reference implementation is `backend/app/identity/`.

| Thing | Convention | Example |
|---|---|---|
| Persistence port | `<Entity>Repository` (`Protocol`) in `domain/` | `WorkspaceRepository` |
| Value object with rules | `<Entity><Field>`, a frozen dataclass that validates in `__post_init__` | `WorkspaceName` |
| Domain limits | module constants `<ENTITY>_<FIELD>_MAX_LENGTH`; migrations, the Core Table and tests reuse them | `WORKSPACE_NAME_MAX_LENGTH = 80` |
| Use cases | callable classes `<Verb><Noun>` in `app/service.py`; the snake_case names in the structure blocks below are use cases | `create_workspace` → `CreateWorkspace` |
| Time | `Entity.create(..., now)`; use cases take `clock: Clock = utc_now` | |
| Postgres adapter | `Postgres<Entity>Repository` in `infra/postgres/<entity>_repo.py`; takes an `AsyncConnection` and never commits | `workspace_repo.py` |
| Transactions | one per HTTP request: `app.shared.db.get_connection` (`engine.begin()`), used through `app.shared.http.Connection` | |
| Routes | no `/<bc>` prefix; paths as listed below. Drop the scaffold's prefix in `module.py` with the first route | `/workspaces` |
| Current user | stub until GitHub sign-in: `app.shared.http.CurrentUserId` reads the `X-User-Id` UUID header; missing or invalid → `UnauthorizedError` (401) | |
| Validation | the domain validates values (code per rule, 422); malformed bodies (missing field, bad UUID) map to `invalid_request` (422). Both use the `{"error": {code, message}}` body | `invalid_repository_full_name` |
| Fakes | `backend/tests/unit/fakes.py`; one shared repository test suite runs against both the fake and Postgres | |
| Integration fixtures | `db_conn` and `make_api_client` in `backend/tests/integration/conftest.py`; every test is rolled back | |
| Uniqueness | a DB unique index; the adapter inserts in a SAVEPOINT and turns the violation into a domain `ConflictError` (409); the fake enforces the same rule | `RepositoryAlreadyConnected` |
| Cross-context events | payload-only frozen dataclasses in `app/shared/events/contracts.py` (the bus matches the exact class, and a context may not import another); use cases take `publish: Publish` and the handler passes `bus.publish`; tests use `RecordingPublisher` from `fakes.py` | `RepositoryConnected` |

---

## Identity

GitHub OAuth sign-in, teams and GitHub access.

**Glossary**
- **User**: a person signed in with GitHub.
- **Workspace**: a team that shares repositories.
- **Member**: a user's role in a workspace.
- **GitHub Installation**: the GitHub App's access to an account's repos.
- **Access Token**: credential used to call GitHub on the user's behalf.

**Structure**
```text
identity/
  domain/    user.py, workspace.py, errors.py, repository.py (UserRepository, WorkspaceRepository), ports.py (OAuthProvider)
  app/       service.py (sign_in, create_workspace, list_workspaces, add_member)
  infra/
    http/      handler.py (/auth/github, /auth/callback, /workspaces), dto.py
    postgres/  user_repo.py, workspace_repo.py
    github/    oauth.py (OAuthProvider adapter)
  module.py
```

**Events**
- Publishes `UserSignedUp` on first GitHub login.

---

## Sources

Connecting repositories and Notion pages, receiving GitHub push webhooks.

**Glossary**
- **Repository**: a connected GitHub repo.
- **Branch**: the branch that gets indexed; the default branch only.
- **Commit**: a snapshot of the repo, identified by SHA.
- **Notion Page**: an imported document used as extra context.
- **Webhook Delivery**: one incoming GitHub event.

**Structure**
```text
sources/
  domain/    repository.py (Repository entity), notion_page.py, webhook_delivery.py, errors.py,
             ports.py (RepositoryRepository, NotionPageRepository, GitHubClient, NotionClient)
  app/       service.py (connect_repository, list_connected_repositories, import_notion_page, handle_push, mark_needs_attention)
  infra/
    http/      handler.py (/repositories, /notion/pages, /webhooks/github), dto.py
    postgres/  repository_repo.py, notion_page_repo.py
    github/    client.py, webhook_verifier.py (signature check)
    notion/    client.py
    events/    subscriber.py (UserSignedUp, IndexingFailed)
  module.py
```

**Events**
- Publishes `RepositoryConnected`, `NotionPageImported`, `CommitsPushed` (default branch only; other branches are ignored at the webhook).
- Listens to `UserSignedUp` (set up GitHub access for the workspace) and `IndexingFailed` (mark the source "needs attention").

---

## Indexing

Chunking, embeddings and vector storage.

**Glossary**
- **Index Job**: one run of chunking and embedding for a source.
- **Chunk**: a piece of a file or page that gets embedded.
- **Embedding**: the vector for a chunk, stored in pgvector.
- **Index Version**: the indexed state of a repo at one commit SHA.
- **File Path + Line Range**: where a chunk came from, used for citations.

**Structure**
```text
indexing/
  domain/    index_job.py, chunk.py, index_version.py, chunker.py (pure chunking rules), errors.py,
             ports.py (IndexJobRepository, ChunkStore, SourceFetcher, Embedder)
  app/       service.py (start_job, run_job, publish result)
  infra/
    postgres/  index_job_repo.py, chunk_store.py (pgvector)
    github/    source_fetcher.py (reads files at a commit SHA)
    notion/    source_fetcher.py
    embeddings/ embedder.py
    events/    subscriber.py (RepositoryConnected, NotionPageImported, CommitsPushed)
  module.py
```
No `infra/http/`: Indexing has no public API; job status reaches the UI through Sources.

**Events**
- Publishes `IndexingStarted`, then `SourceIndexed` or `IndexingFailed`.
- Listens to `RepositoryConnected`, `NotionPageImported`, `CommitsPushed`.

---

## Knowledge

RAG chat with file + line citations, and onboarding guide generation. Q&A and the Guide share one BC by decision ([events.md](domain/events.md#decisions)).

**Glossary**
- **Conversation**: a chat thread.
- **Question**: a user's message.
- **Answer**: Claude's reply, built with RAG.
- **Citation**: a link from an answer to a file and its lines.
- **Onboarding Guide**: the generated project overview.

**Structure**
```text
knowledge/
  domain/    conversation.py, answer.py, citation.py, onboarding_guide.py, errors.py,
             ports.py (ConversationRepository, GuideRepository, VectorStore, LLMClient)
  app/       chat_service.py (ask, rate_answer), guide_service.py (generate_guide)
  infra/
    http/      handler.py (/conversations, /answers/{id}/rating, /guides), dto.py
    postgres/  conversation_repo.py, guide_repo.py, vector_store.py (read-only pgvector search)
    claude/    llm_client.py
    events/    subscriber.py (SourceIndexed)
  module.py
```

**Events**
- Listens to `SourceIndexed`: switches chat to the new Index Version and regenerates the guide.
- `QuestionAsked`, `AnswerGenerated`, `AnswerRated`, `OnboardingGuideGenerated` stay inside the BC.
- Reads vectors through its own `VectorStore` port; never imports `indexing/`.
