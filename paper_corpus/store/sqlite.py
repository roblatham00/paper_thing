import sqlite3
import json
from pathlib import Path


def normalize_author_name(name: str) -> str:
    return " ".join(
        "".join(c for c in name.lower() if c.isalnum() or c.isspace()).split()
    )


class SQLiteStore:
    def __init__(self, path="corpus.db"):
        self.path = Path(path)
        self.conn = sqlite3.connect(self.path)
        self._init_schema()

    def _init_schema(self):
        cur = self.conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS raw_bibtex (
            bibtex_key TEXT PRIMARY KEY,
            raw_bibtex TEXT
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS papers (
            paper_id TEXT PRIMARY KEY,
            title TEXT,
            abstract TEXT,
            year INTEGER,
            venue TEXT,
            metadata TEXT
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS content_units (
            unit_id TEXT,
            paper_id TEXT,
            type TEXT,
            text TEXT,
            PRIMARY KEY (unit_id, paper_id)
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS resolution_log (
            bibtex_key TEXT,
            provider TEXT,
            method TEXT,
            confidence REAL
        )
        """)

        # 🔹 NEW: authors table
        cur.execute("""
        CREATE TABLE IF NOT EXISTS authors (
            author_id TEXT PRIMARY KEY,
            name TEXT,
            normalized_name TEXT,
            orcid TEXT
        )
        """)

        # 🔹 NEW: paper_authors join table
        cur.execute("""
        CREATE TABLE IF NOT EXISTS paper_authors (
            paper_id TEXT,
            author_id TEXT,
            author_position INTEGER,
            PRIMARY KEY (paper_id, author_id)
        )
        """)

        self.conn.commit()

    # ---------- existing methods ----------

    def save_raw_bibtex(self, entry):
        self.conn.execute(
            "INSERT OR IGNORE INTO raw_bibtex VALUES (?, ?)",
            (entry.bibtex_key, entry.raw_bibtex),
        )
        self.conn.commit()

    def save_resolution(self, bibtex_key, resolution):
        self.conn.execute(
            "INSERT INTO resolution_log VALUES (?, ?, ?, ?)",
            (
                bibtex_key,
                resolution.get("provider"),
                resolution["method"],
                resolution["confidence"],
            ),
        )
        self.conn.commit()

    def upsert_paper(self, paper):
        self.conn.execute(
            """
            INSERT OR REPLACE INTO papers
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                paper.paper_id,
                paper.title,
                paper.abstract,
                paper.year,
                paper.venue,
                json.dumps({
                    "authors": paper.authors,
                    "external_ids": paper.external_ids,
                    "fields_of_study": paper.fields_of_study,
                    "citation_count": paper.citation_count,
                }),
            ),
        )
        self.conn.commit()

    def upsert_content_unit(self, unit_id, paper_id, type, text):
        self.conn.execute(
            """
            INSERT OR REPLACE INTO content_units
            VALUES (?, ?, ?, ?)
            """,
            (unit_id, paper_id, type, text),
        )
        self.conn.commit()

    # ---------- NEW author helpers ----------

    def upsert_author(self, author_id: str, name: str, orcid: str | None = None):
        self.conn.execute(
            """
            INSERT INTO authors (author_id, name, normalized_name, orcid)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(author_id) DO UPDATE SET
                name = excluded.name,
                normalized_name = excluded.normalized_name,
                orcid = COALESCE(authors.orcid, excluded.orcid)
            """,
            (author_id, name, normalize_author_name(name), orcid),
        )
        self.conn.commit()

    def link_paper_author(self, paper_id: str, author_id: str, position: int):
        self.conn.execute(
            """
            INSERT OR IGNORE INTO paper_authors
            VALUES (?, ?, ?)
            """,
            (paper_id, author_id, position),
        )
        self.conn.commit()

