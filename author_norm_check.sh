#!/usr/bin/env bash

DB="corpus.db"

if [ ! -f "$DB" ]; then
  echo "❌ Database file '$DB' not found."
  exit 1
fi

echo "🔍 Author normalization sanity test"
echo "==================================="

echo
echo "📊 Table counts:"
sqlite3 "$DB" <<EOF
SELECT 'papers', COUNT(*) FROM papers
UNION ALL
SELECT 'authors', COUNT(*) FROM authors
UNION ALL
SELECT 'paper_authors', COUNT(*) FROM paper_authors;
EOF

echo
echo "👤 Top authors by paper count:"
sqlite3 -cmd ".mode column" -cmd ".headers on" "$DB" <<EOF
SELECT
  a.name,
  COUNT(*) AS papers
FROM authors a
JOIN paper_authors pa ON a.author_id = pa.author_id
GROUP BY a.author_id
ORDER BY papers DESC
LIMIT 10;
EOF

echo
echo "🔗 Sample paper → author links:"
sqlite3 -cmd ".mode c

