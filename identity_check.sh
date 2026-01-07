#!/usr/bin/env bash
set -euo pipefail

DB="identity.db"

if [[ ! -f "$DB" ]]; then
  echo "❌ Identity database not found: $DB"
  exit 1
fi

echo "✅ Found identity database: $DB"
echo

# ------------------------------------------------------------
# Resolution runs
# ------------------------------------------------------------

echo "== Resolution runs =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  run_id,
  started_at,
  completed_at,
  strategy,
  notes
FROM resolution_run
ORDER BY started_at DESC;
SQL

# ------------------------------------------------------------
# Identity counts per run
# ------------------------------------------------------------

echo
echo "== Identity counts per run =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  r.run_id,
  COUNT(i.identity_id) AS identity_count
FROM resolution_run r
LEFT JOIN author_identity i
  ON r.run_id = i.run_id
GROUP BY r.run_id
ORDER BY r.started_at DESC;
SQL

# ------------------------------------------------------------
# Identity membership summary
# ------------------------------------------------------------

echo
echo "== Identity membership (sample) =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  i.identity_id,
  i.label,
  COUNT(m.author_id) AS author_rows,
  ROUND(i.confidence, 2) AS confidence
FROM author_identity i
LEFT JOIN author_identity_member m
  ON i.identity_id = m.identity_id
GROUP BY i.identity_id
ORDER BY author_rows DESC
LIMIT 20;
SQL

# ------------------------------------------------------------
# Evidence summary
# ------------------------------------------------------------

echo
echo "== Evidence by type =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  evidence_type,
  COUNT(*) AS count
FROM identity_evidence
GROUP BY evidence_type
ORDER BY count DESC;
SQL

# ------------------------------------------------------------
# ORCID-related evidence
# ------------------------------------------------------------

echo
echo "== ORCID evidence (sample) =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  identity_id,
  author_id,
  evidence_value AS orcid,
  strength,
  source
FROM identity_evidence
WHERE evidence_type LIKE '%orcid%'
LIMIT 20;
SQL

# ------------------------------------------------------------
# Cross-identity relations (conflicts / similarity)
# ------------------------------------------------------------

echo
echo "== Identity relations (conflicts / similarity) =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  identity_a,
  identity_b,
  relation_type,
  ROUND(strength, 2) AS strength
FROM identity_relation
ORDER BY strength DESC;
SQL

echo
echo "✅ Identity inspection complete."

