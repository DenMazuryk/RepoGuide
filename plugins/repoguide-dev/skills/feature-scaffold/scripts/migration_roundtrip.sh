#!/usr/bin/env bash
# Apply the new head, prove downgrade works, re-apply, then show the table(s) (LOG.md step 4).
#
#   migration_roundtrip.sh [table ...]

set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

make migrate
(cd backend && uv run alembic downgrade -1 && uv run alembic upgrade head && uv run alembic current)

for table in "$@"; do
  echo "--- \\d $table"
  docker compose exec -T db psql -U repoguide -d repoguide -c "\\d $table"
done
echo "roundtrip ok"
