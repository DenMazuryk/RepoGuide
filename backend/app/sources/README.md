# Sources

**Why:** keeps track of what RepoGuide knows about — connected GitHub repos and imported Notion pages — and notices when they change.

## Terms
- **Repository**: a connected GitHub repo.
- **Branch**: the branch that gets indexed; the default branch only.
- **Commit**: a snapshot of the repo, identified by SHA.
- **Notion Page**: an imported document used as extra context.
- **Webhook Delivery**: one incoming GitHub event.

## Events
- **Publishes:** `RepositoryConnected`, `NotionPageImported`, `CommitsPushed` (default branch only)
- **Listens to:** `UserSignedUp` (set up GitHub access), `IndexingFailed` (mark the source "needs attention")

## Open items
- `RepositoryConnected` is published inside the request's transaction, before it commits. If the commit
  then fails, subscribers have seen a repository that does not exist. Fix it with publish-after-commit
  (or an outbox) when Indexing starts reacting to the event.

Full structure: [docs/bc-map.md#sources](../../../docs/bc-map.md#sources)
