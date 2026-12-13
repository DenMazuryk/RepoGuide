# RepoGuide frontend

Next.js (App Router, TypeScript). UI for all bounded contexts, talking to the backend API.
No design system yet: run `/sdlc:design-system` before the first UI feature.

From the repo root use `make dev`, `make test`, `make lint`. Inside `frontend/`:

```bash
pnpm dev        # http://localhost:3000
pnpm test       # vitest
pnpm lint       # eslint
pnpm typecheck  # tsc --noEmit
```
