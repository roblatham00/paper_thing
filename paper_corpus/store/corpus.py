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
        self.conn.row_factory = sqlite3.Row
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
            doi TEXT,
            title TEXT,
            year INTEGER,
            venue TEXT,
            metadata TEXT
        )
        """)

        cur.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_papers_doi
            ON papers(doi)
            WHERE doi IS NOT NULL;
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

        cur.execute("""
        CREATE TABLE IF NOT EXISTS paper_references (
            citing_paper_id TEXT NOT NULL,
            cited_paper_id  TEXT NOT NULL,
            source          TEXT NOT NULL,
            created_at      TEXT NOT NULL,
            PRIMARY KEY (citing_paper_id, cited_paper_id),
            FOREIGN KEY (citing_paper_id) REFERENCES papers(paper_id)
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS paper_abstracts (
            abstract_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id       TEXT NOT NULL,
            source         TEXT NOT NULL,
            abstract_text  TEXT NOT NULL,
            language       TEXT DEFAULT 'en',
            version        TEXT,
            retrieved_at   TEXT NOT NULL,
            confidence     REAL,
            is_selected    INTEGER DEFAULT 0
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

    def upsert_paper(self, paper) -> bool:
        cur = self.conn.execute(
            """
            INSERT OR IGNORE INTO papers
              (paper_id, title, doi, year, venue, metadata)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                paper.paper_id,
                paper.title,
                paper.doi,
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

        # true if a new row (paper) was actually inserted
        return cur.rowcount == 1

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

    def insert_abstract(
        self,
        paper_id: str,
        source: str,
        abstract_text: str,
        confidence: float | None = None,
        select: bool = False,
    ):
        self.conn.execute(
            """
            INSERT INTO paper_abstracts
              (paper_id, source, abstract_text, confidence, retrieved_at, is_selected)
            VALUES (?, ?, ?, ?, datetime('now'), ?)
            """,
            (paper_id, source, abstract_text, confidence, int(select)),
        )

        self.conn.commit()

    def fetch_abstracts(self, selected_only: bool = True):
        """
        Fetch abstracts with minimal context for embedding.
        """
        if selected_only:
            query = """
            SELECT
              pa.abstract_id,
              pa.abstract_text,
              p.title
            FROM paper_abstracts pa
            JOIN papers p
              ON pa.paper_id = p.paper_id
            WHERE pa.is_selected = 1
            """
        else:
            query = """
            SELECT
              pa.abstract_id,
              pa.abstract_text,
              p.title
            FROM paper_abstracts pa
            JOIN papers p
              ON pa.paper_id = p.paper_id
            """

        return self.conn.execute(query).fetchall()


    def has_selected_abstract(self, paper_id: str) -> bool:
        cur = self.conn.execute(
            """
            SELECT 1
            FROM paper_abstracts
            WHERE paper_id = ?
              AND is_selected = 1
            LIMIT 1
            """,
            (paper_id,),
        )
        return cur.fetchone() is not None


    def has_abstract_from_source(self, paper_id: str, source: str) -> bool:
        cur = self.conn.execute(
            """
            SELECT 1
            FROM paper_abstracts
            WHERE paper_id = ?
              AND source = ?
            LIMIT 1
            """,
            (paper_id, source),
        )
        return cur.fetchone() is not None


    def close(self):
        self.conn.close()

    def insert_reference(
        self,
        citing_paper_id: str,
        cited_paper_id: str,
        source: str,
    ):
        """
        Record a citation edge between two papers.

        The cited paper is not required to exist yet.
        """
        self.conn.execute(
            """
            INSERT OR IGNORE INTO paper_references
              (citing_paper_id, cited_paper_id, source, created_at)
            VALUES (?, ?, ?, datetime('now'))
            """,
            (citing_paper_id, cited_paper_id, source),
        )
        self.conn.commit()

