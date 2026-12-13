---
status: Accepted
owner: "Architect"
reviewers: []
updated_at: "2026-12-13"
stage: "00"
---

# 0002 — Build one backend as a modular monolith of four hexagonal bounded contexts linked by events

- **Status:** Accepted
- **Date:** 2026-12-13
- **Deciders:** project owner

## Context

The domain splits into four bounded contexts (Identity, Sources, Indexing, Knowledge), defined in docs/bc-map.md and ARCHITECTURE.md. Indexing talks to external services and runs long jobs; Knowledge depends on Claude. We need boundaries that keep vendors out of business logic and let contexts change independently, without the cost of separate services at the start.

## Decision drivers

- Vendor APIs (GitHub, Notion, Claude, embeddings) will change; business logic must not.
- Domain and app logic must be unit-testable with fake adapters.
- One small team, early stage: one deployable is cheaper to run and debug.

## Considered options

1. **Modular monolith, hexagonal BCs (`domain/app/infra`), cross-BC events on an in-memory bus.**
2. **Layered handler/service/repo per BC** — fewer files, vendor code mixed into services.
3. **Microservices per BC** — independent deploys, a broker from day one.

## Decision outcome

**Chosen:** Option 1. Ports and adapters isolate vendors; events keep BCs decoupled; a single process keeps operations simple. import-linter (`make arch-test`) enforces the boundaries.

## Consequences

**Positive**
- A BC can later move to its own service by swapping the bus for a broker.
- Fast unit tests on domain and app layers.

**Negative**
- More files and indirection than a layered design.
- The in-memory bus loses events on restart and runs indexing in-process; a durable queue will be needed.

**Neutral**
- Adding a BC requires updating ARCHITECTURE.md, bc-map.md and the import-linter contract.

## Links

- [ARCHITECTURE.md](../../ARCHITECTURE.md), [docs/bc-map.md](../bc-map.md)
- Related ADR: [0003](0003-postgres-pgvector-single-store.md)
