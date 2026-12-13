---
status: Accepted
owner: "Architect"
reviewers: []
updated_at: "2026-12-13"
stage: "00"
---

# 0001 — Use Python + FastAPI for the backend and Next.js for the frontend

- **Status:** Accepted
- **Date:** 2026-12-13
- **Deciders:** project owner

## Context

RepoGuide is a greenfield SaaS: a web UI, an HTTP API, a code-indexing pipeline and RAG over the Claude API. The stack is named in README.md and AGENTS.md; this ADR records why, so it is not re-litigated per feature.

## Decision drivers

- The core work is text processing, chunking, embeddings and LLM calls, where Python has the strongest libraries.
- The Anthropic SDK is first-class in Python and TypeScript.
- A team-facing web app with chat and a generated guide needs a mainstream React framework.

## Considered options

1. **Python + FastAPI backend, Next.js frontend** — async API, Pydantic validation, separate React app.
2. **Full-stack TypeScript (Next.js API routes or Node backend)** — one language end to end.

## Decision outcome

**Chosen:** Option 1. Python fits the indexing and RAG workload; FastAPI gives async I/O for many outbound calls (GitHub, Notion, Claude, embeddings) with typed contracts.

## Consequences

**Positive**
- Mature ecosystem for parsing code, chunking and embeddings.
- OpenAPI generated from FastAPI can type the frontend client.

**Negative**
- Two languages and two toolchains (uv + pnpm) to maintain.

**Neutral**
- Deploy target (Railway or Fly.io) is still open; both run this stack.

## Links

- [README.md](../../README.md), [AGENTS.md](../../AGENTS.md) §Stack
- Map: [architecture-map.md](../architecture-map.md) §Stack
