# Indexing

**Why:** turns source files and pages into searchable chunks with embeddings, so answers can cite exact files and lines. No HTTP API of its own.

## Terms
- **Index Job**: one run of chunking and embedding for a source.
- **Chunk**: a piece of a file or page that gets embedded.
- **Embedding**: the vector for a chunk, stored in pgvector.
- **Index Version**: the indexed state of a repo at one commit SHA.
- **File Path + Line Range**: where a chunk came from, used for citations.

## Events
- **Publishes:** `IndexingStarted`, `SourceIndexed`, `IndexingFailed`
- **Listens to:** `RepositoryConnected`, `NotionPageImported`, `CommitsPushed`

Full structure: [docs/bc-map.md#indexing](../../../docs/bc-map.md#indexing)
