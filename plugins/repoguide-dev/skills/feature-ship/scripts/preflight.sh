#!/usr/bin/env bash
# Ship preflight (LOG.md snags #8, #9): find out *before* committing what will block push and PR.
# Prints one line per check, then KEY=value lines the skill reads. Exit 0 always; the skill decides.

set -uo pipefail
ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "not inside a git repo"; exit 0; }
cd "$ROOT"

say() { printf '%-14s %s\n' "$1" "$2"; }

BRANCH="$(git branch --show-current)"
DEFAULT="$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null | sed 's#^origin/##')"
DEFAULT="${DEFAULT:-master}"
[[ "$BRANCH" == "$DEFAULT" ]] && say branch "ON DEFAULT ($BRANCH): create a feature branch first" || say branch "$BRANCH (base $DEFAULT)"

DIRTY="$(git status --porcelain | wc -l | tr -d ' ')"
say worktree "$DIRTY changed/untracked path(s)"

if git remote get-url origin >/dev/null 2>&1; then
  say remote "$(git remote get-url origin)"
  UPSTREAM="$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null || true)"
  if [[ -n "$UPSTREAM" ]]; then
    say upstream "$UPSTREAM, ahead $(git rev-list --count '@{u}..HEAD') / behind $(git rev-list --count 'HEAD..@{u}')"
  else
    say upstream "none (first push needs -u)"
  fi
else
  say remote "MISSING: no origin"
fi

if command -v gh >/dev/null 2>&1; then
  if gh auth status >/dev/null 2>&1; then GH=ok; say gh "installed, logged in"
  else GH=unauthenticated; say gh "installed, NOT logged in: user runs: ! gh auth login"; fi
  # `gh pr view` returns the branch's latest PR in any state, so a merged PR looked "open".
  EXISTING_PR="$(gh pr list --head "$BRANCH" --state open --json url -q '.[0].url // empty' 2>/dev/null || true)"
  MERGED_PR=""
  if [[ -n "$EXISTING_PR" ]]; then
    say pr "already open: $EXISTING_PR"
  else
    MERGED_PR="$(gh pr list --head "$BRANCH" --state merged --json url -q '.[0].url // empty' 2>/dev/null || true)"
    [[ -n "$MERGED_PR" ]] && say pr "branch already merged in $MERGED_PR: create a new feature branch"
  fi
else
  GH=missing; EXISTING_PR=""; MERGED_PR=""
  say gh "MISSING: user runs: ! brew install gh && gh auth login"
fi

# Is `git push` denied for Claude by a permission rule? (settings.json had "Bash(git push *)" in deny.)
PUSH=allowed
for f in .claude/settings.json .claude/settings.local.json "$HOME/.claude/settings.json"; do
  [[ -f "$f" ]] || continue
  if python3 - "$f" <<'PY'
import json, sys
deny = json.load(open(sys.argv[1])).get("permissions", {}).get("deny", [])
sys.exit(0 if any(r.startswith("Bash(git push") for r in deny) else 1)
PY
  then PUSH="denied-by:$f"; fi
done
[[ "$PUSH" == allowed ]] && say push "not denied by settings" || say push "DENIED for Claude (${PUSH#denied-by:}): user pushes with ! git push"

echo
echo "BRANCH=$BRANCH"
echo "DEFAULT=$DEFAULT"
echo "DIRTY=$DIRTY"
echo "GH=$GH"
[[ "$PUSH" == allowed ]] && echo "PUSH=allowed" || echo "PUSH=denied"
echo "EXISTING_PR=$EXISTING_PR"
echo "MERGED_PR=$MERGED_PR"
