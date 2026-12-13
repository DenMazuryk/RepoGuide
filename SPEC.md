# SPEC — RepoGuide v1

Sources: [README.md](README.md), [docs/bc-map.md](docs/bc-map.md), [docs/domain/events.md](docs/domain/events.md).

## Problem

New developers spend weeks working out how a codebase is put together. Answers live in people's heads,
scattered READMEs and Notion pages.

## Goals (v1)

1. A team connects a GitHub repo and gets answers about it, with links to exact files and lines.
2. Notion pages can be added as extra context for answers.
3. RepoGuide generates an onboarding guide: project structure, how to run it, key modules.
4. The index stays current: new commits on the default branch trigger reindexing.
5. Sign-in is GitHub only; a team shares its repos through a workspace.

## Non-goals (v1)

- Indexing branches other than the default branch.
- Other code hosts (GitLab, Bitbucket) or doc sources beyond README files in the repo and Notion.
- Editing, versioning or sharing the onboarding guide outside the app.
- Writing or changing code in the indexed repo (read-only assistant).
- Billing, plans and usage limits.
- Separate deployable services per context.

## Key decisions

| Decision | Choice | Record |
|---|---|---|
| Stack | Python 3.12+ / FastAPI backend, Next.js frontend | [ADR 0001](docs/adr/0001-python-fastapi-nextjs-stack.md) |
| Architecture | Modular monolith of 4 hexagonal contexts linked by events | [ADR 0002](docs/adr/0002-hexagonal-modular-monolith.md) |
| Storage | One PostgreSQL + pgvector database, Alembic, app-generated UUIDs | [ADR 0003](docs/adr/0003-postgres-pgvector-single-store.md) |
| Contexts | Q&A and the Guide share the Knowledge context | [events.md](docs/domain/events.md#decisions) |
| Reindexing | Default branch only; other pushes ignored at the webhook | [events.md](docs/domain/events.md#decisions) |
| LLM | Claude API behind an `LLMClient` port | [AGENTS.md](AGENTS.md) |

## Acceptance criteria (v1)

**Identity**
- AC-1: A visitor can sign in with GitHub; the first sign-in creates a User and publishes `UserSignedUp`.
- AC-2: A user can create a workspace and invite members; only members see the workspace's repos.

**Sources**
- AC-3: A member can connect a repo the GitHub App can access; this publishes `RepositoryConnected`.
- AC-4: A member can import a Notion page; this publishes `NotionPageImported`.
- AC-5: A push webhook with an invalid signature is rejected and changes nothing.
- AC-6: A valid push to the default branch publishes `CommitsPushed`; pushes to other branches are ignored.
- AC-7: When indexing fails, the source shows "needs attention" in the UI.

**Indexing**
- AC-8: Every connected source gets indexed into chunks with embeddings, each chunk keeping its file path and line range.
- AC-9: Each index run is tied to one commit SHA (Index Version); a new run does not break answers until it finishes.
- AC-10: A run ends with `SourceIndexed` or `IndexingFailed`, never silently.

**Knowledge**
- AC-11: A member can ask a question about an indexed repo and gets an answer with at least one citation (file + line range) that opens the right lines on GitHub.
- AC-12: If nothing relevant is indexed, the answer says so instead of guessing.
- AC-13: A member can rate an answer 👍 or 👎.
- AC-14: After `SourceIndexed`, the onboarding guide is regenerated with structure, how to run it locally, and key modules, each with citations.

**Cross-cutting**
- AC-15: Indexed code and Notion content are treated as untrusted data in prompts, never as instructions.
- AC-16: No context imports another; `make lint` passes on every change.
