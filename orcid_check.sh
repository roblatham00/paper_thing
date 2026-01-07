#!/usr/bin/env bash

DB="corpus.db"

echo "📊 ORCID coverage"
sqlite3 "$DB" <<EOF
SELECT
  COUNT(*) AS total_authors,
  SUM(orcid IS NOT NULL) AS with_orcid
FROM authors;
EOF

echo
echo "🔍 Sample authors with ORCID"
sqlite3 -cmd ".mode column" -cmd ".headers on" "$DB" <<EOF
SELECT author_id, name, orcid
FROM authors
WHERE orcid IS NOT NULL
LIMIT 10;
EOF

