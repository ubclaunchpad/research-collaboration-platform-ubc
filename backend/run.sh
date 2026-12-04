#!/usr/bin/env bash
# Full local data run: CS listing -> OpenAlex matches -> joined file -> qmd index.
# Writes local files only, never Supabase (no --apply).
#
#   cd backend && ./run.sh
#
# Needs OPENALEX_MAILTO in backend/.env. Afterwards set
# RESEARCHERS_FILE=app/crawler/data/output/researchers_qmd.json in .env
# and restart `uv run fastapi dev`.
set -euo pipefail
cd "$(dirname "$0")"

OUT=app/crawler/data/output
LISTING=$OUT/cs_professors.json

echo "== 1/3 match profs to OpenAlex (a few minutes)"
uv run --env-file .env python -m app.openalex.match "$LISTING" "$OUT/matches.json"
# stop before step 3 overwrites the working search index with empty data
grep -q '"status": "matched"' "$OUT/matches.json" || {
  echo "no profs matched, see \"reason\" in $OUT/matches.json"; exit 1; }

echo "== 2/3 join listing + matches"
uv run python -m app.load "$LISTING" "$OUT/matches.json" --qmd-out "$OUT/researchers_qmd.json"

echo "== 3/3 rebuild qmd index"
uv run python -m app.search.qmd_search index "$OUT/researchers_qmd.json"

echo "== test search"
uv run python -m app.search.qmd_search search "machine learning, human-computer interaction"
