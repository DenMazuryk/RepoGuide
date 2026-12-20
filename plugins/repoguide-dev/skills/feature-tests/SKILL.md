---
name: feature-tests
description: Run RepoGuide's check chain for one bounded context in one step — scoped pytest (unit, integration or both), ruff check + format, import contracts, mypy, plus an advisory mypy over the context's tests — and report a per-step table decided on exit codes. Use after writing or changing code in backend/app/<context>/, when asked to "run the tests/lint/typecheck for <context>", and as the pre-ship gate with scope `full` (make test + make lint + make typecheck).
argument-hint: "<identity|sources|indexing|knowledge> [unit|integration|all|full]"
---

# /feature-tests — one command for the check chain

Replaces the hand-typed chain from LOG.md (prompts #3, #6, #8, #10: five commands each time, only the
test path changed).

## Run it

```bash
bash "<this skill's base directory>/scripts/check.sh" <context> [scope]
```

- `<context>`: `identity`, `sources`, `indexing` or `knowledge`. If the user did not name one, infer it from
  the files changed (`git status --short backend/app/`); if more than one context changed, run once per context.
- `scope` (default `all`):
  - `unit`: tests/unit/test_<context>_*.py, no database
  - `integration`: starts Postgres and migrates (`make migrate`), then tests/integration/test_<context>_*.py
  - `all`: unit + integration
  - `full`: `make test`, `make lint`, `make typecheck`. Use this before saying a change is done or before shipping (AGENTS.md)

Run it with a long timeout (up to 10 min for `full`). Do not pipe it through `tail` or `head`: the script
already prints only the failing logs, and the exit code is the verdict.

## Read the result

The script ends with a table: `STEP  EXIT  RESULT`, then the log directory.

- Exit 0: everything required passed. Report the table to the user in a compact form (counts from pytest).
- Exit ≠ 0: at least one required step failed; its last 60 log lines are printed above the table.
  - `ruff format`: run `cd backend && uv run ruff format app/<context> tests ../migrations`, then re-run.
  - `lint-imports`: a boundary is broken. Fix the import, **never** edit `backend/.importlinter`.
  - `pytest integration` with a connection error: Docker is not running; tell the user, do not retry blindly.
  - Anything else: fix the cause, then re-run the **same scope**. Don't widen to `full` until it is green.
- `mypy tests (advisory)` = `warn`: mypy's config only covers `app/`, so test-side type errors (e.g. a fake
  drifting from its Protocol port) are otherwise invisible. Report them; fix them if they're in files you touched.
- Exit 64: bad arguments or not inside the repo.

## Rules

- Never weaken a test or a contract to get green.
- After a fix, re-run the script instead of running single tools by hand, so the table stays the record.
