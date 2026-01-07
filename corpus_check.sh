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
SELECT 'papers' AS table_name, COUNT(*) AS rows FROM papers
UNION ALL
SELECT 'authors', COUNT(*) FROM authors
UNION ALL
SELECT 'paper_authors', COUNT(*) FROM paper_authors
UNION ALL
SELECT 'content_units', COUNT(*) FROM content_units;
SQL

echo
echo "- Content units without papers:"
sqlite3 "$DB" <<'SQL'
SELECT COUNT(*)
FROM content_units c
LEFT JOIN papers p
  ON c.paper_id = p.paper_id
WHERE p.paper_id IS NULL;
SQL

# ------------------------------------------------------------
# NEW: Author inspection with ORCID visibility
# ------------------------------------------------------------

echo
echo "== Authors (sample, including ORCID when present) =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  author_id,
  name,
  normalized_name,
  CASE
    WHEN orcid IS NOT NULL THEN orcid
    ELSE '(no ORCID)'
  END AS orcid
FROM authors
ORDER BY name
LIMIT 20;
SQL

echo
echo "== ORCID coverage summary =="
sqlite3 "$DB" <<'SQL'
SELECT
  COUNT(*) AS total_authors,
  SUM(orcid IS NOT NULL) AS authors_with_orcid,
  ROUND(100.0 * SUM(orcid IS NOT NULL) / COUNT(*), 2) AS pct_with_orcid
FROM authors;
SQL

echo
echo "== Authors with ORCID only (sample) =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  name,
  orcid
FROM authors
WHERE orcid IS NOT NULL
ORDER BY name
LIMIT 20;
SQL

echo
echo "== Abstract snippets (selected abstracts) =="
sqlite3 corpus.db -header -column <<'SQL'
SELECT
  p.paper_id,
  substr(p.title, 1, 50) || CASE WHEN length(p.title) > 50 THEN '…' ELSE '' END AS title,
  substr(
    replace(replace(p.abstract, char(10), ' '), char(13), ' '),
    1,
    200
  ) || CASE
         WHEN length(p.abstract) > 200 THEN '…'
         ELSE ''
       END AS abstract_snippet
FROM papers p
WHERE p.abstract IS NOT NULL
ORDER BY length(p.abstract) DESC
LIMIT 10;
SQL

echo
echo "✅ Sanity check complete."

