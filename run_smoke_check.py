#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

from paper_corpus.store.faiss_index import FaissIndex


def check_file(path: Path, label: str) -> None:
    if not path.exists():
        raise RuntimeError(f"Missing {label}: {path}")


def check_tables(conn: sqlite3.Connection, required: list[str]) -> None:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    tables = {row[0] for row in rows}
    missing = [name for name in required if name not in tables]
    if missing:
        raise RuntimeError(f"Missing tables: {', '.join(missing)}")


def fetch_count(conn: sqlite3.Connection, query: str, params: tuple) -> int:
    row = conn.execute(query, params).fetchone()
    return int(row[0]) if row else 0


def check_corpus(corpus_db: Path) -> None:
    conn = sqlite3.connect(corpus_db)
    check_tables(conn, ["papers", "paper_abstracts"])
    papers = fetch_count(conn, "SELECT COUNT(*) FROM papers", ())
    abstracts = fetch_count(conn, "SELECT COUNT(*) FROM paper_abstracts", ())
    conn.close()

    if papers == 0:
        raise RuntimeError("No papers found in corpus.db")
    if abstracts == 0:
        raise RuntimeError("No abstracts found in corpus.db")

    print(f"[OK] corpus.db papers={papers} abstracts={abstracts}")


def check_embeddings(embeddings_db: Path, model: str) -> int:
    conn = sqlite3.connect(embeddings_db)
    check_tables(conn, ["abstract_embeddings"])
    count = fetch_count(
        conn,
        "SELECT COUNT(*) FROM abstract_embeddings WHERE model = ?",
        (model,),
    )
    conn.close()

    if count == 0:
        raise RuntimeError(f"No embeddings found for model '{model}'")

    print(f"[OK] embeddings.db model='{model}' count={count}")
    return count


def check_faiss(index_path: Path, dim: int) -> list[int]:
    index = FaissIndex(dim=dim, index_path=index_path)
    index.load()

    total = index.index.ntotal if index.index is not None else 0
    if total == 0:
        raise RuntimeError("FAISS index is empty")
    if total != len(index.abstract_ids):
        raise RuntimeError(
            "FAISS id map length does not match index size"
        )

    print(f"[OK] faiss index vectors={total}")
    return index.abstract_ids


def check_metadata(corpus_db: Path, abstract_ids: list[int]) -> None:
    sample = abstract_ids[:5]
    if not sample:
        raise RuntimeError("No abstract IDs available for metadata check")

    conn = sqlite3.connect(corpus_db)
    placeholders = ",".join("?" for _ in sample)
    rows = conn.execute(
        f"SELECT COUNT(*) FROM paper_abstracts WHERE abstract_id IN ({placeholders})",
        sample,
    ).fetchone()
    conn.close()

    found = int(rows[0]) if rows else 0
    if found != len(sample):
        raise RuntimeError(
            "Sample abstract IDs missing from corpus metadata"
        )

    print(f"[OK] metadata sample size={found}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Smoke-check corpus, embeddings, and FAISS artifacts"
    )
    parser.add_argument("--corpus-db", default="corpus.db")
    parser.add_argument("--embeddings-db", default="embeddings.db")
    parser.add_argument(
        "--index-path",
        default="faiss/abstracts_specter2.faiss",
    )
    parser.add_argument("--model", default="allenai/specter2_base")
    parser.add_argument("--dim", type=int, default=768)

    args = parser.parse_args()
    corpus_db = Path(args.corpus_db)
    embeddings_db = Path(args.embeddings_db)
    index_path = Path(args.index_path)

    check_file(corpus_db, "corpus db")
    check_file(embeddings_db, "embeddings db")
    check_file(index_path, "FAISS index")
    check_file(index_path.with_suffix(".ids.npy"), "FAISS id map")

    check_corpus(corpus_db)
    embedding_count = check_embeddings(embeddings_db, args.model)
    abstract_ids = check_faiss(index_path, args.dim)

    if embedding_count != len(abstract_ids):
        raise RuntimeError(
            "Embedding count does not match FAISS index size"
        )

    check_metadata(corpus_db, abstract_ids)

    print("Smoke check complete.")


if __name__ == "__main__":
    main()
