#!/usr/bin/env bash
set -euo pipefail

DB="${1:-corpus.db}"

echo "== Corpus database: $DB =="

# ------------------------------------------------------------
# Tables
# ------------------------------------------------------------
echo
echo "== Tables =="
sqlite3 "$DB" ".tables"

# ------------------------------------------------------------
# Papers
# ------------------------------------------------------------
echo
echo "== Papers (sample) =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  paper_id,
  title,
  year,
  COALESCE(doi, '<none>') AS doi
FROM papers
ORDER BY year DESC
LIMIT 5;
SQL

# ------------------------------------------------------------
# Abstracts
# ------------------------------------------------------------
echo
echo "== Abstracts (sample snippets) =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  pa.abstract_id,
  pa.paper_id,
  substr(pa.abstract_text, 1, 120) || '...' AS abstract_snippet,
  pa.source,
  pa.is_selected
FROM paper_abstracts pa
ORDER BY pa.abstract_id
LIMIT 5;
SQL

# ------------------------------------------------------------
# NEW: Reference counts per paper
# ------------------------------------------------------------
echo
echo "== Reference counts per paper (top citing papers) =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  pr.citing_paper_id,
  p.title,
  COUNT(*) AS n_references
FROM paper_references pr
JOIN papers p
  ON p.paper_id = pr.citing_paper_id
GROUP BY pr.citing_paper_id
ORDER BY n_references DESC
LIMIT 5;
SQL

# ------------------------------------------------------------
# NEW: Sample references for a few papers
# ------------------------------------------------------------
echo
echo "== Sample paper references (citing → cited) =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  pr.citing_paper_id,
  substr(p.title, 1, 50) || '...' AS citing_title,
  pr.cited_paper_id,
  pr.source
FROM paper_references pr
JOIN papers p
  ON p.paper_id = pr.citing_paper_id
ORDER BY pr.citing_paper_id
LIMIT 10;
SQL

# ------------------------------------------------------------
# NEW: References where cited paper is already in corpus
# ------------------------------------------------------------
echo
echo "== References with cited paper present in corpus =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  pr.citing_paper_id,
  substr(p1.title, 1, 40) || '...' AS citing_title,
  pr.cited_paper_id,
  substr(p2.title, 1, 40) || '...' AS cited_title
FROM paper_references pr
JOIN papers p1
  ON p1.paper_id = pr.citing_paper_id
JOIN papers p2
  ON p2.paper_id = pr.cited_paper_id
LIMIT 10;
SQL

echo
echo "Corpus check complete."

