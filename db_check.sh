#!/usr/bin/env bash
set -euo pipefail

DB="corpus.db"

if [[ ! -f "$DB" ]]; then
  echo "❌ Database not found: $DB"
  exit 1
fi

echo "✅ Found database: $DB"
echo

echo "== Table row counts =="
sqlite3 "$DB" <<'SQL'
.headers on
.mode column
SELECT 'raw_bibtex'     AS table_name, COUNT(*) AS rows FROM raw_bibtex
UNION ALL
SELECT 'papers',        COUNT(*) FROM papers
UNION ALL
SELECT 'content_units', COUNT(*) FROM content_units
UNION ALL
SELECT 'resolution_log',COUNT(*) FROM resolution_log;
SQL
echo

echo "== Resolution methods =="
sqlite3 "$DB" <<'SQL'
.headers on
.mode column
SELECT method, COUNT(*) AS count
FROM resolution_log
GROUP BY method
ORDER BY count DESC;
SQL
echo

echo "== Papers missing abstracts =="
sqlite3 "$DB" <<'SQL'
.headers on
.mode column
SELECT paper_id, title
FROM papers
WHERE abstract IS NULL OR abstract = '';
SQL
echo

echo "== Sample papers =="
sqlite3 "$DB" <<'SQL'
.headers on
.mode column
SELECT paper_id, year, venue, substr(title, 1, 60) AS title
FROM papers
ORDER BY year DESC
LIMIT 5;
SQL
echo

echo "== Sample abstracts (content_units) =="
sqlite3 "$DB" <<'SQL'
.headers on
.mode column
SELECT paper_id, substr(text, 1, 80) AS abstract_snippet
FROM content_units
WHERE type = 'abstract'
LIMIT 5;
SQL
echo

echo "== Basic integrity checks =="

echo "- Papers without content units:"
sqlite3 "$DB" <<'SQL'
SELECT COUNT(*)
FROM papers p
LEFT JOIN content_units c
  ON p.paper_id = c.paper_id
WHERE c.paper_id IS NULL;
SQL

echo "- Content units without papers:"
sqlite3 "$DB" <<'SQL'
SELECT COUNT(*)
FROM content_units c
LEFT JOIN papers p
  ON c.paper_id = p.paper_id
WHERE p.paper_id IS NULL;
SQL

echo
echo "✅ Sanity check complete."

