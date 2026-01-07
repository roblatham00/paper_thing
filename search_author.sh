#!/usr/bin/env bash

DB="corpus.db"

if [ $# -lt 1 ]; then
  echo "Usage: $0 \"Author Name\""
  exit 1
fi

AUTHOR="$1"

if [ ! -f "$DB" ]; then
  echo "❌ Database file '$DB' not found."
  exit 1
fi

echo "🔎 Papers matching author: $AUTHOR"
echo "----------------------------------------"

sqlite3 -cmd ".mode column" -cmd ".headers on" "$DB" <<EOF
SELECT DISTINCT
  p.paper_id,
  p.title,
  p.year,
  p.venue
FROM papers p,
     json_each(p.metadata, '\$.authors') AS a
WHERE lower(json_extract(a.value, '\$.name')) = lower('$AUTHOR')
ORDER BY p.year DESC;
EOF

echo
echo "✅ Query complete."

