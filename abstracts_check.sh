#!/usr/bin/env bash
set -euo pipefail

DB="${1:-corpus.db}"

echo "== Abstracts check: $DB =="

# ------------------------------------------------------------
# Abstract counts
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
# Abstracts with missing text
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
# Sample papers (IDs only)
# ------------------------------------------------------------
echo
echo "== Sample papers =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  paper_id,
  substr(title, 1, 60) || '...' AS title
FROM papers
ORDER BY year DESC
LIMIT 3;
SQL

# ------------------------------------------------------------
# NEW: All abstracts for sample papers
# ------------------------------------------------------------
echo
echo "== All abstracts for sample papers =="
sqlite3 "$DB" -header -column <<'SQL'
WITH sample_papers AS (
  SELECT paper_id
  FROM papers
  ORDER BY year DESC
  LIMIT 3
)
SELECT
  pa.paper_id,
  pa.abstract_id,
  pa.source,
  pa.confidence,
  pa.is_selected,
  substr(pa.abstract_text, 1, 200) || '...' AS abstract_snippet
FROM paper_abstracts pa
JOIN sample_papers sp
  ON sp.paper_id = pa.paper_id
ORDER BY pa.paper_id, pa.confidence DESC, pa.abstract_id;
SQL

echo
echo "Abstracts check complete."

