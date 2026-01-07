#!/usr/bin/env bash
set -euo pipefail

DB="corpus.db"

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 <ORCID>"
  echo "Example:"
  echo "  $0 0000-0002-1825-0097"
  echo "  $0 https://orcid.org/0000-0002-1825-0097"
  exit 1
fi

ORCID="$1"

# Normalize ORCID (strip URL if present)
ORCID="${ORCID#https://orcid.org/}"

if [[ ! -f "$DB" ]]; then
  echo "❌ Database not found: $DB"
  exit 1
fi

echo "🔍 Papers associated with ORCID: $ORCID"
echo

sqlite3 "$DB" -header -column <<SQL
SELECT
  p.paper_id,
  p.title,
  p.year,
  p.venue,
  pa.author_position,
  a.name AS author_name,
  a.orcid
FROM authors a
JOIN paper_authors pa
  ON a.author_id = pa.author_id
JOIN papers p
  ON pa.paper_id = p.paper_id
WHERE a.orcid = '$ORCID'
ORDER BY p.year DESC, pa.author_position

