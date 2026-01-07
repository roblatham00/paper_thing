#!/usr/bin/env bash
set -euo pipefail

DB="identity.db"

if [[ ! -f "$DB" ]]; then
  echo "❌ Identity database not found: $DB"
  exit 1
fi

echo "== Resolution runs =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT run_id, strategy, started_at, completed_at
FROM resolution_run
ORDER BY started_at DESC;
SQL

echo
echo "== Identity sizes =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  i.identity_id,
  i.label,
  COUNT(m.author_id) AS members,
  ROUND(i.confidence, 2) AS confidence
FROM author_identity i
LEFT JOIN author_identity_member m
  ON i.identity_id = m.identity_id
GROUP BY i.identity_id
ORDER BY members DESC;
SQL

echo
echo "== Evidence by type =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT evidence_type, COUNT(*) AS count
FROM identity_evidence
GROUP BY evidence_type
ORDER BY count DESC;
SQL

echo
echo "== Name similarity evidence (sample) =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  identity_id,
  author_id,
  evidence_value AS similar_to,
  ROUND(strength, 2) AS strength
FROM identity_evidence
WHERE evidence_type = 'name_similarity'
LIMIT 20;
SQL

echo
echo "== Cross-identity similarity relations (with labels) =="
sqlite3 "$DB" -header -column <<'SQL'
SELECT
  r.identity_a,
  ia.label AS identity_a_label,
  r.identity_b,
  ib.label AS identity_b_label,
  r.relation_type,
  ROUND(r.strength, 2) AS strength
FROM identity_relation r
JOIN author_identity ia
  ON r.identity_a = ia.identity_id
JOIN author_identity ib
  ON r.identity_b = ib.identity_id
ORDER BY r.strength DESC;
SQL

echo
echo "✅ Identity inspection complete."

