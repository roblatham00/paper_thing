#!/usr/bin/env bash
set -euo pipefail

DB="${1:-corpus.db}"

echo "== Abstracts check: $DB =="

# ------------------------------------------------------------
# How many abstracts exist?
# ------------------------------------------------------------
echo
echo "== Abstract counts =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  COUNT(*) AS total_abstracts,
  SUM(is_selected) AS selected_abstracts
FROM paper_abstracts;
SQL

# ------------------------------------------------------------
# Abstracts by source
# ------------------------------------------------------------
echo
echo "== Abstracts by source =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  source,
  COUNT(*) AS n
FROM paper_abstracts
GROUP BY source
ORDER BY n DESC;
SQL

# ------------------------------------------------------------
# Abstracts with missing text (should be zero)
# ------------------------------------------------------------
echo
echo "== Abstracts with NULL or empty text =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  COUNT(*) AS bad_abstracts
FROM paper_abstracts
WHERE abstract_text IS NULL
   OR length(trim(abstract_text)) = 0;
SQL

# ------------------------------------------------------------
# Sample abstract snippets
# ------------------------------------------------------------
echo
echo "== Sample abstract snippets =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  pa.abstract_id,
  pa.paper_id,
  substr(pa.abstract_text, 1, 120) || '...' AS snippet,
  pa.source,
  pa.is_selected
FROM paper_abstracts pa
ORDER BY pa.abstract_id
LIMIT 5;
SQL

# ------------------------------------------------------------
# Selected abstracts joined to papers (sanity check)
# ------------------------------------------------------------
echo
echo "== Selected abstracts joined to papers =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  pa.abstract_id,
  p.paper_id,
  substr(p.title, 1, 60) || '...' AS title,
  substr(pa.abstract_text, 1, 80) || '...' AS snippet
FROM paper_abstracts pa
JOIN papers p
  ON p.paper_id = pa.paper_id
WHERE pa.is_selected = 1
ORDER BY pa.abstract_id
LIMIT 5;
SQL

echo
echo "Abstracts check complete."

