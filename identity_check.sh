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


CORPUS_DB="corpus.db"

echo
echo "== Cross-identity similarity relations (name + ORCID, **REFERENCING CORPUS.DB**) =="
sqlite3 "$DB" -header -column <<SQL
ATTACH DATABASE '$CORPUS_DB' AS corpus;

WITH identity_orcid AS (
  SELECT
    identity_id,
    MAX(
      CASE
        WHEN evidence_type = 'orcid_match' THEN evidence_value
        ELSE NULL
      END
    ) AS orcid
  FROM identity_evidence
  GROUP BY identity_id
),
identity_name AS (
  SELECT
    m.identity_id,
    MIN(a.name) AS name
  FROM author_identity_member m
  JOIN corpus.authors a
    ON m.author_id = a.author_id
  GROUP BY m.identity_id
)
SELECT
  r.identity_a,
  na.name        AS identity_a_name,
  oa.orcid       AS identity_a_orcid,
  r.identity_b,
  nb.name        AS identity_b_name,
  ob.orcid       AS identity_b_orcid,
  r.relation_type,
  ROUND(r.strength, 2) AS strength
FROM identity_relation r
LEFT JOIN identity_name na
  ON r.identity_a = na.identity_id
LEFT JOIN identity_name nb
  ON r.identity_b = nb.identity_id
LEFT JOIN identity_orcid oa
  ON r.identity_a = oa.identity_id
LEFT JOIN identity_orcid ob
  ON r.identity_b = ob.identity_id
ORDER BY r.strength DESC;
SQL



echo
echo "✅ Identity inspection complete."

