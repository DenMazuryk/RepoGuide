# Domain events and bounded contexts

## Events

| # | Event | Context | Trigger |
|---|---|---|---|
| 1 | `UserSignedUp` | Identity & Workspace | First GitHub OAuth login |
| 2 | `RepositoryConnected` | Sources | User selects a repo |
| 3 | `NotionPageImported` | Sources | User imports a Notion page |
| 4 | `CommitsPushed` | Sources | GitHub push webhook |
| 5 | `IndexingStarted` | Indexing | Reaction to 2, 3 or 4 |
| 6 | `SourceIndexed` | Indexing | Chunks and embeddings saved |
| 7 | `IndexingFailed` | Indexing | Parse, embedding or API error |
| 8 | `QuestionAsked` | Knowledge | User sends a chat message |
| 9 | `AnswerGenerated` | Knowledge | Claude replied with citations |
| 10 | `AnswerRated` | Knowledge | User gives 👍 or 👎 |
| 11 | `OnboardingGuideGenerated` | Knowledge | Reaction to 6 |

## Payloads

Defined in `backend/app/shared/events/contracts.py`. IDs and plain values only.

| Event | Fields | Published by |
|---|---|---|
| `RepositoryConnected` | `repository_id`, `workspace_id`, `full_name`, `default_branch`, `connected_at` | `sources.app.service.ConnectRepository`, after the row is added |

## Bounded contexts and glossary

### Identity & Workspace
- **User**: a person signed in with GitHub.
- **Workspace**: a team that shares repositories.
- **Member**: a user's role in a workspace.
- **GitHub Installation**: the GitHub App's access to an account's repos.
- **Access Token**: credential used to call GitHub on the user's behalf.

### Sources
- **Repository**: a connected GitHub repo.
- **Branch**: the branch that gets indexed.
- **Commit**: a snapshot of the repo, identified by SHA.
- **Notion Page**: an imported document used as extra context.
- **Webhook Delivery**: one incoming GitHub event.

### Indexing
- **Index Job**: one run of chunking and embedding for a source.
- **Chunk**: a piece of a file or page that gets embedded.
- **Embedding**: the vector for a chunk, stored in pgvector.
- **Index Version**: the indexed state of a repo at one commit SHA.
- **File Path + Line Range**: where a chunk came from, used for citations.

### Knowledge (Q&A + Guide)
- **Conversation**: a chat thread.
- **Question**: a user's message.
- **Answer**: Claude's reply, built with RAG.
- **Citation**: a link from an answer to a file and its lines.
- **Onboarding Guide**: the generated project overview.

## Decisions

### 1. Q&A and the Guide stay together under Knowledge
- Both read the same index, call Claude the same way and cite files the same way.
- Splitting now would add a service boundary or event contract for no real gain.
- Revisit if the Guide gets its own lifecycle: editing, versioning, sharing or scheduled refreshes.

### 2. Reindex only the default branch on push
- New team members onboard onto the default branch, not onto feature branches.
- Avoids multiplying embedding cost and near-duplicate chunks in pgvector.
- Keeps citations stable: one Index Version per repo, tied to one commit SHA.
- The webhook ignores pushes to other branches.
- Later: let users add a few extra branches per repo (e.g. `develop`).
