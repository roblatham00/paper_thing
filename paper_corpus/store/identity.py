import sqlite3
import json
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, Iterable


class IdentityStore:
    """
    Phase-2 identity storage.

    This store is append-oriented and versioned by resolution_run.
    It NEVER modifies corpus.db.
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
            PRAGMA foreign_keys = ON;

            CREATE TABLE IF NOT EXISTS resolution_run (
                run_id            TEXT PRIMARY KEY,
                started_at        TEXT NOT NULL,
                completed_at      TEXT,
                input_corpus_hash TEXT,
                strategy          TEXT,
                parameters        TEXT,
                notes             TEXT
            );

            CREATE TABLE IF NOT EXISTS author_identity (
                identity_id  TEXT PRIMARY KEY,
                run_id       TEXT NOT NULL,
                label        TEXT,
                confidence   REAL,
                created_at   TEXT NOT NULL,
                FOREIGN KEY (run_id) REFERENCES resolution_run(run_id)
            );

            CREATE TABLE IF NOT EXISTS author_identity_member (
                identity_id TEXT NOT NULL,
                author_id   TEXT NOT NULL,
                confidence  REAL,
                PRIMARY KEY (identity_id, author_id),
                FOREIGN KEY (identity_id) REFERENCES author_identity(identity_id)
            );

            CREATE TABLE IF NOT EXISTS identity_evidence (
                evidence_id    TEXT PRIMARY KEY,
                identity_id    TEXT NOT NULL,
                author_id      TEXT,
                evidence_type  TEXT NOT NULL,
                evidence_value TEXT,
                strength       REAL,
                source         TEXT,
                details        TEXT,
                FOREIGN KEY (identity_id) REFERENCES author_identity(identity_id)
            );

            CREATE TABLE IF NOT EXISTS identity_relation (
                identity_a    TEXT NOT NULL,
                identity_b    TEXT NOT NULL,
                relation_type TEXT NOT NULL,
                strength      REAL,
                details       TEXT,
                PRIMARY KEY (identity_a, identity_b, relation_type),
                FOREIGN KEY (identity_a) REFERENCES author_identity(identity_id),
                FOREIGN KEY (identity_b) REFERENCES author_identity(identity_id)
            );
            """
        )
        self.conn.commit()

    # ------------------------------------------------------------------
    # Resolution runs
    # ------------------------------------------------------------------

    def start_run(
        self,
        strategy: str,
        input_corpus_hash: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None,
        notes: Optional[str] = None,
    ) -> str:
        run_id = str(uuid.uuid4())
        self.conn.execute(
            """
            INSERT INTO resolution_run
              (run_id, started_at, input_corpus_hash, strategy, parameters, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                datetime.utcnow().isoformat(),
                input_corpus_hash,
                strategy,
                json.dumps(parameters) if parameters else None,
                notes,
            ),
        )
        self.conn.commit()
        return run_id

    def complete_run(self, run_id: str):
        self.conn.execute(
            """
            UPDATE resolution_run
            SET completed_at = ?
            WHERE run_id = ?
            """,
            (datetime.utcnow().isoformat(), run_id),
        )
        self.conn.commit()

    # ------------------------------------------------------------------
    # Identities
    # ------------------------------------------------------------------

    def create_identity(
        self,
        run_id: str,
        label: Optional[str] = None,
        confidence: Optional[float] = None,
    ) -> str:
        identity_id = str(uuid.uuid4())
        self.conn.execute(
            """
            INSERT INTO author_identity
              (identity_id, run_id, label, confidence, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                identity_id,
                run_id,
                label,
                confidence,
                datetime.utcnow().isoformat(),
            ),
        )
        self.conn.commit()
        return identity_id

    def add_identity_member(
        self,
        identity_id: str,
        author_id: str,
        confidence: Optional[float] = None,
    ):
        self.conn.execute(
            """
            INSERT OR IGNORE INTO author_identity_member
              (identity_id, author_id, confidence)
            VALUES (?, ?, ?)
            """,
            (identity_id, author_id, confidence),
        )
        self.conn.commit()

    # ------------------------------------------------------------------
    # Evidence
    # ------------------------------------------------------------------

    def add_evidence(
        self,
        identity_id: str,
        evidence_type: str,
        author_id: Optional[str] = None,
        evidence_value: Optional[str] = None,
        strength: Optional[float] = None,
        source: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.conn.execute(
            """
            INSERT INTO identity_evidence
              (evidence_id, identity_id, author_id,
               evidence_type, evidence_value,
               strength, source, details)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                identity_id,
                author_id,
                evidence_type,
                evidence_value,
                strength,
                source,
                json.dumps(details) if details else None,
            ),
        )
        self.conn.commit()

    # ------------------------------------------------------------------
    # Cross-identity relations (conflicts, similarity)
    # ------------------------------------------------------------------

    def add_identity_relation(
        self,
        identity_a: str,
        identity_b: str,
        relation_type: str,
        strength: Optional[float] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.conn.execute(
            """
            INSERT OR REPLACE INTO identity_relation
              (identity_a, identity_b, relation_type, strength, details)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                identity_a,
                identity_b,
                relation_type,
                strength,
                json.dumps(details) if details else None,
            ),
        )
        self.conn.commit()

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def close(self):
        self.conn.close()

