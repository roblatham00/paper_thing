#!/usr/bin/env bash
set -euo pipefail

EMBED_DB="${1:-embeddings.db}"
CORPUS_DB="${2:-corpus.db}"

echo "== Embeddings database: $EMBED_DB =="

# ------------------------------------------------------------
# Tables
# ------------------------------------------------------------
echo
echo "== Tables =="
sqlite3 "$EMBED_DB" ".tables"

# ------------------------------------------------------------
# Embedding counts by model
# ------------------------------------------------------------
echo
echo "== Embedding counts by model =="
sqlite3 "$EMBED_DB" -header -column <<'SQL'
SELECT
  model,
  COUNT(*) AS embeddings,
  MIN(dimensions) AS min_dim,
  MAX(dimensions) AS max_dim
FROM abstract_embeddings
GROUP BY model;
SQL

# ------------------------------------------------------------
# Coverage vs abstracts
# ------------------------------------------------------------
if [[ -f "$CORPUS_DB" ]]; then
  echo
  echo "== Embedding coverage vs abstracts =="

  sqlite3 "$CORPUS_DB" -header -column <<SQL
ATTACH DATABASE '$EMBED_DB' AS emb;

SELECT
  COUNT(*) AS total_abstracts,
  SUM(
    EXISTS (
      SELECT 1
      FROM emb.abstract_embeddings ae
      WHERE ae.abstract_id = pa.abstract_id
    )
  ) AS abstracts_with_embeddings
FROM paper_abstracts pa;
SQL
else
  echo
  echo "(corpus.db not found — skipping coverage check)"
fi

# ------------------------------------------------------------
# Sample embeddings
# ------------------------------------------------------------
echo
echo "== Sample embeddings (first 10) =="
sqlite3 "$EMBED_DB" -header -column <<'SQL'
SELECT
  embedding_id,
  abstract_id,
  model,
  dimensions,
  length(vector) AS bytes,
  created_at
FROM abstract_embeddings
ORDER BY embedding_id
LIMIT 10;
SQL

# ------------------------------------------------------------
# Largest embeddings (sanity)
# ------------------------------------------------------------
echo
echo "== Largest embeddings by byte size =="
sqlite3 "$EMBED_DB" -header -column <<'SQL'
SELECT
  embedding_id,
  model,
  dimensions,
  length(vector) AS bytes
FROM abstract_embeddings
ORDER BY bytes DESC
LIMIT 5;
SQL

echo
echo "Embedding check complete."

