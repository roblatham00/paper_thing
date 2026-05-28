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
sqlite3 -cmd ".mode column" -cmd ".headers on" "$DB" <<EOF
SELECT
  p.paper_id,
  p.title,
  a.name AS author,
  pa.author_position
FROM paper_authors pa
JOIN papers  p ON p.paper_id  = pa.paper_id
JOIN authors a ON a.author_id = pa.author_id
ORDER BY p.paper_id, pa.author_position
LIMIT 20;
EOF

echo
echo "🧪 Possible duplicates (same normalized_name, different author_id):"
sqlite3 -cmd ".mode column" -cmd ".headers on" "$DB" <<EOF
SELECT
  normalized_name,
  COUNT(*)            AS variants,
  GROUP_CONCAT(name, ' | ') AS names
FROM authors
GROUP BY normalized_name
HAVING variants > 1
ORDER BY variants DESC
LIMIT 20;
EOF

echo
echo "✅ Done."
