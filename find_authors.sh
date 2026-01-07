#!/usr/bin/env bash

DB="corpus.db"

if [ $# -lt 1 ]; then
  echo "Usage: $0 \"search string\""
  exit 1
fi

QUERY="$1"

if [ ! -f "$DB" ]; then
  echo "❌ Database file '$DB' not found."
  exit 1
fi

echo "🔎 Authors matching: \"$QUERY\""
echo "----------------------------------------"

sqlite3 -cmd ".mode column" -cmd ".headers on" "$DB" <<EOF
SELECT
  author_id,
  name,
  orcid
FROM authors
WHERE
  lower(name) LIKE lower('%$QUERY%')
   OR lower(normalized_name) LIKE lower('%$QUERY%')
ORDER BY name;
EOF

echo
echo "✅ Author search complete."

