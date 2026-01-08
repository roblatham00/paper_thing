import sqlite3
from typing import Optional


class EmbeddingStore:
    """
    Storage for derived embedding artifacts.

    This store is intentionally isolated from:
      - corpus.db (facts)
      - identity.db (hypotheses)

    Embeddings are treated as:
      - model-dependent
      - reproducible
      - replaceable
    """

    def __init__(self, path: str):
        self.path = path
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------

    def _init_schema(self):
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS abstract_embeddings (
                embedding_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                abstract_id    INTEGER NOT NULL,
                model          TEXT NOT NULL,
                vector         BLOB NOT NULL,
                dimensions     INTEGER NOT NULL,
                created_at     TEXT NOT NULL,
                UNIQUE (abstract_id, model)
            );
            """
        )
        self.conn.commit()

    # ------------------------------------------------------------------
    # Insert / update
    # ------------------------------------------------------------------

    def insert_embedding(
        self,
        abstract_id: int,
        model: str,
        vector: bytes,
        dimensions: int,
    ):
        """
        Insert or replace an embedding for a given abstract + model.

        Replacement is intentional: embeddings are derived artifacts.
        """
        self.conn.execute(
            """
            INSERT OR REPLACE INTO abstract_embeddings
              (abstract_id, model, vector, dimensions, created_at)
            VALUES (?, ?, ?, ?, datetime('now'))
            """,
            (abstract_id, model, vector, dimensions),
        )
        self.conn.commit()

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def has_embedding(self, abstract_id: int, model: str) -> bool:
        """
        Check whether an embedding already exists.
        """
        row = self.conn.execute(
            """
            SELECT 1
            FROM abstract_embeddings
            WHERE abstract_id = ? AND model = ?
            LIMIT 1
            """,
            (abstract_id, model),
        ).fetchone()
        return row is not None

    def fetch_embedding(
        self,
        abstract_id: int,
        model: str,
    ) -> Optional[bytes]:
        """
        Fetch raw embedding bytes (no decoding).
        """
        row = self.conn.execute(
            """
            SELECT vector
            FROM abstract_embeddings
            WHERE abstract_id = ? AND model = ?
            """,
            (abstract_id, model),
        ).fetchone()

        if row is None:
            return None

        return row["vector"]

    def count_embeddings(self, model: Optional[str] = None) -> int:
        """
        Count embeddings, optionally filtered by model.
        """
        if model:
            row = self.conn.execute(
                """
                SELECT COUNT(*) AS n
                FROM abstract_embeddings
                WHERE model = ?
                """,
                (model,),
            ).fetchone()
        else:
            row = self.conn.execute(
                """
                SELECT COUNT(*) AS n
                FROM abstract_embeddings
                """
            ).fetchone()

        return row["n"]

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def close(self):
        self.conn.close()

