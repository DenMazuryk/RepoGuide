#!/usr/bin/env bash
# Scoped check chain for one bounded context (LOG.md prompts #3, #6, #8, #10).
#
#   check.sh <context> [unit|integration|all|full]
#
# unit         pytest tests/unit/test_<context>_*.py
# integration  pytest tests/integration/test_<context>_*.py   (starts Postgres + migrates first)
# all          both of the above                               (default)
# full         make test + make lint + make typecheck          (the pre-ship gate)
#
# Then, for every scope but `full`: ruff check, ruff format --check, lint-imports, mypy,
# and an advisory mypy over the context's tests (mypy's config only covers app/).
# Decides on exit codes, never on scraped text; prints the log tail only for failed steps.

set -uo pipefail

CONTEXT="${1:-}"
SCOPE="${2:-all}"
CONTEXTS="identity sources indexing knowledge"

if [[ -z "$CONTEXT" || " $CONTEXTS " != *" $CONTEXT "* ]]; then
  echo "usage: check.sh <identity|sources|indexing|knowledge> [unit|integration|all|full]" >&2
  exit 64
fi

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "not inside the repo" >&2; exit 64; }
BACKEND="$ROOT/backend"
LOGS="$(mktemp -d "${TMPDIR:-/tmp}/repoguide-check.XXXXXX")"
declare -a NAMES=() CODES=() KINDS=()
FAILED=0

run() { # run <name> <required|advisory> <dir> <cmd...>
  local name="$1" kind="$2" dir="$3"; shift 3
  local log="$LOGS/${#NAMES[@]}.log"
  (cd "$dir" && "$@") >"$log" 2>&1
  local code=$?
  NAMES+=("$name"); CODES+=("$code"); KINDS+=("$kind")
  if [[ $code -ne 0 ]]; then
    [[ "$kind" == required ]] && FAILED=1
    echo "----- $name failed (exit $code), last 60 lines of $log -----"
    tail -n 60 "$log"
  fi
}

tests_for() { # tests_for <unit|integration> -> space-separated test files for the context
  compgen -G "$BACKEND/tests/$1/test_${CONTEXT}_*.py" | sed "s#^$BACKEND/##" | tr '\n' ' '
}

if [[ "$SCOPE" == full ]]; then
  run "make test" required "$ROOT" make test
  run "make lint" required "$ROOT" make lint
  run "make typecheck" required "$ROOT" make typecheck
else
  UNIT="$(tests_for unit)"
  INTEG="$(tests_for integration)"
  if [[ "$SCOPE" == unit || "$SCOPE" == all ]]; then
    if [[ -n "$UNIT" ]]; then
      # shellcheck disable=SC2086
      run "pytest unit" required "$BACKEND" uv run pytest -q $UNIT
    else
      echo "note: no tests/unit/test_${CONTEXT}_*.py yet"
    fi
  fi
  if [[ "$SCOPE" == integration || "$SCOPE" == all ]]; then
    if [[ -n "$INTEG" ]]; then
      run "db up + migrate" required "$ROOT" make migrate
      # shellcheck disable=SC2086
      run "pytest integration" required "$BACKEND" uv run pytest -q $INTEG
    else
      echo "note: no tests/integration/test_${CONTEXT}_*.py yet"
    fi
  fi
  run "ruff check" required "$BACKEND" uv run ruff check "app/$CONTEXT" app/shared tests ../migrations
  run "ruff format" required "$BACKEND" uv run ruff format --check "app/$CONTEXT" app/shared tests ../migrations
  run "lint-imports" required "$BACKEND" uv run lint-imports
  run "mypy app" required "$BACKEND" uv run mypy
  # shellcheck disable=SC2086
  [[ -n "$UNIT$INTEG" ]] && run "mypy tests (advisory)" advisory "$BACKEND" \
    uv run mypy --strict --explicit-package-bases tests/unit/fakes.py $UNIT $INTEG
fi

echo
echo "check.sh $CONTEXT $SCOPE"
printf '%-24s %-6s %s\n' STEP EXIT RESULT
for i in "${!NAMES[@]}"; do
  if [[ ${CODES[$i]} -eq 0 ]]; then result=ok
  elif [[ ${KINDS[$i]} == advisory ]]; then result="warn (advisory)"
  else result=FAIL; fi
  printf '%-24s %-6s %s\n' "${NAMES[$i]}" "${CODES[$i]}" "$result"
done
echo "logs: $LOGS"
exit $FAILED
