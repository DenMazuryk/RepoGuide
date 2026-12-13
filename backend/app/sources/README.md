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

Full structure: [docs/bc-map.md#sources](../../../docs/bc-map.md#sources)
