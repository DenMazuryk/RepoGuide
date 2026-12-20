---
name: feature-ship
description: Ship a finished RepoGuide slice — preflight (branch, gh installed and logged in, whether git push is denied for Claude), full gate (make test/lint/typecheck), one Conventional Commit per layer, push (by the user when settings deny it), and a PR against the default branch with summary, review notes, test plan and open items. Use when the user asks to commit, push, open a PR or "ship" a slice built with /feature-scaffold.
argument-hint: "[context] [short slice name]"
disable-model-invocation: true
---

# /feature-ship — commits per layer, push and PR, without surprises

Replaces LOG.md prompts #11–#15: 5 prompts and 2 environment blockers (a denied push, missing `gh`),
which together cost more friction than the code itself. Blockers are found **first**, not after committing.

## 1. Preflight

Run `bash <this skill's base directory>/scripts/preflight.sh` and read the `KEY=value` lines at the end.

- `BRANCH` equals `DEFAULT`: create `feat/<context>-<slice>` (`git switch -c`) before any commit.
- `GH=missing` / `unauthenticated`: tell the user right now that the PR step needs
  `! brew install gh && gh auth login` (or `! gh auth login`). Carry on with the commits meanwhile.
- `PUSH=denied`: Claude must not try `git push`, because it fails without a prompt (`.claude/settings.json`
  denies it). Plan for the user to run `! git push -u origin <branch>`. Don't suggest weakening the rule.
- `EXISTING_PR` set (an **open** PR for this branch): you'll push new commits to that PR; don't create another.
- `MERGED_PR` set: this branch was already merged. Create `feat/<context>-<slice>` before any commit, then open a new PR.

## 2. Gate

Run `bash <plugin>/skills/feature-tests/scripts/check.sh <context> full`, where `<plugin>` is two
directories above this skill's base directory. Don't commit on red. Fix it, or stop and report.

## 3. Commits, one per layer

Look at `git status --short`, group the paths and commit them in this order, skipping empty groups.
Use Conventional Commits with the context as scope:

| Order | Paths | Message |
|---|---|---|
| 1 | `backend/app/<ctx>/domain/`, `tests/unit/test_<ctx>_<entity>.py` | `feat(<ctx>): add <Entity> entity, <rules> and repository port` |
| 2 | `migrations/versions/<new>.py` | `feat(<ctx>): add migration for <table> table` |
| 3 | `backend/app/<ctx>/infra/postgres/`, `tests/integration/conftest.py`, `tests/integration/test_<ctx>_*_repo.py`, the drift test | `feat(<ctx>): add Postgres <Entity>Repository adapter` |
| 4 | `backend/app/<ctx>/app/`, `tests/unit/fakes.py`, `tests/unit/test_<ctx>_service.py` | `feat(<ctx>): add <UseCase> and <UseCase> use cases` |
| 5 | `backend/app/shared/` (if touched) | `feat(shared): <what>`, committed on its own, before the layer that needs it |
| 6 | `backend/app/<ctx>/infra/http/`, `module.py`, API tests | `feat(<ctx>): add <METHOD> /<path> endpoints` |
| 7 | docs (`docs/`, `LOG.md`, READMEs) | `docs: <what>` |

- Stage explicit paths only (`git add <paths>`), never `git add -A`. Never stage `.env*`, `.idea/`,
  `.claude/settings.local.json`, `.venv/`, `node_modules/` or `.next/`.
- Use `git commit -q -m`. If a pre-commit hook fails, fix it and make a new commit; don't amend.
- Add the attribution trailers only if the session's system reminder gives them.
- Show the user `git log --oneline <default>..HEAD`.

## 4. Push

- `PUSH=allowed`: `git push -u origin <branch>`.
- `PUSH=denied`: stop and ask the user to run `! git push -u origin <branch>` (or `! git push` if the
  upstream exists). Continue when the push output appears in the conversation.

## 5. Pull request

Write the body to the session scratchpad as `pr-body.md` with these sections:
- **Summary**: one line per layer, from the commits.
- **Notes for review**: stubs (e.g. the `X-User-Id` auth stub), changes to `app.shared`, route-prefix or
  other convention changes, missing FKs.
- **Test plan**: the `check.sh … full` table as a checked list, plus the migration round trip.
- **Open follow-ups**: the open items from /feature-scaffold's report (bc-map drift, etc.).

Then:
- `GH=ok`: `gh pr create --base <DEFAULT> --head <branch> --title "<type>(<ctx>): <slice>" --body-file <scratchpad>/pr-body.md`,
  and report the URL.
- `gh` not usable: give the user the compare URL from the push output, the title, and the full path to `pr-body.md`.

Never merge, and never run `gh pr merge` (settings ask for it on purpose).
