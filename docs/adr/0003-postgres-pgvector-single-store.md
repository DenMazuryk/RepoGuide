---
status: Accepted
owner: "Architect"
reviewers: []
updated_at: "2026-12-13"
stage: "00"
---

# 0003 — Store relational data and vectors in one PostgreSQL + pgvector database, migrated with Alembic, with app-generated UUIDs

- **Status:** Accepted
- **Date:** 2026-12-13
- **Deciders:** project owner

## Context

RepoGuide stores users, workspaces, sources, index jobs and conversations, plus embeddings for every chunk. Answers must cite chunks back to file paths and lines, so vectors and their metadata are queried together.

## Decision drivers

- Vector search results must join to chunk metadata (file path, line range, index version).
- One datastore keeps local dev, backups and deploy simple.
- Schema changes must be reviewable and reversible.

## Considered options

1. **PostgreSQL 16 + pgvector, Alembic, app-generated UUIDs.**
2. **PostgreSQL for relational data + a dedicated vector DB** — better scale for huge corpora, two stores to sync.

## Decision outcome

**Chosen:** Option 1. Per-team repos are small enough for pgvector; one transaction covers a chunk and its vector.

## Consequences

**Positive**
- Citations come from the same query as the similarity search.
- One `docker compose` service for local dev.

**Negative**
- pgvector index tuning is needed as corpora grow; a dedicated vector DB may be revisited at scale.

**Neutral**
- Each table is owned by one BC; Knowledge reads Indexing's vector table read-only through its own adapter.
- One Alembic revision per change; applied migrations are never edited.

## Links

- [AGENTS.md](../../AGENTS.md) §Code conventions
- Related ADR: [0002](0002-hexagonal-modular-monolith.md)
