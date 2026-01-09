#!/usr/bin/env python3
from __future__ import annotations

import sqlite3
import numpy as np

from paper_corpus.store.faiss_index import FaissIndex


EMBEDDINGS_DB = "embeddings.db"
CORPUS_DB = "corpus.db"
FAISS_INDEX_PATH = "faiss/abstracts_specter2.faiss"
DIM = 768
K = 5


def load_one_embedding():
    conn = sqlite3.connect(EMBEDDINGS_DB)
    conn.row_factory = sqlite3.Row

    # Pick any available model automatically
    row = conn.execute(
        """
        SELECT abstract_id, vector, model
        FROM abstract_embeddings
        ORDER BY abstract_id
        LIMIT 1
        """
    ).fetchone()

    conn.close()

    if not row:
        raise RuntimeError("No embeddings found to test")

    embedding = np.frombuffer(row["vector"], dtype=np.float32)
    embedding = embedding / np.linalg.norm(embedding) # normalize
    print(f"Using model: {row['model']}")
    return row["abstract_id"], embedding


def lookup_abstracts(abstract_ids):
    conn = sqlite3.connect(CORPUS_DB)
    conn.row_factory = sqlite3.Row

    qmarks = ",".join("?" for _ in abstract_ids)
    rows = conn.execute(
        f"""
        SELECT
          pa.abstract_id,
          substr(p.title, 1, 60) || '...' AS title,
          substr(pa.abstract_text, 1, 120) || '...' AS snippet
        FROM paper_abstracts pa
        JOIN papers p
          ON p.paper_id = pa.paper_id
        WHERE pa.abstract_id IN ({qmarks})
        """,
        abstract_ids,
    ).fetchall()

    conn.close()
    return {row["abstract_id"]: row for row in rows}


def main():
    print("== FAISS index check ==")

    query_abstract_id, query_embedding = load_one_embedding()
    print(f"Query abstract_id: {query_abstract_id}")

    index = FaissIndex(
        dim=DIM,
        index_path=FAISS_INDEX_PATH,
    )
    index.load()

    results = index.search(query_embedding, k=K)

    abstract_ids = [aid for aid, _ in results]
    meta = lookup_abstracts(abstract_ids)

    print()
    print("Nearest neighbors:")
    for rank, (aid, score) in enumerate(results, start=1):
        row = meta.get(aid)
        print(f"{rank:2d}. abstract_id={aid}  score={score:.4f}")
        if row:
            print(f"    title:   {row['title']}")
            print(f"    snippet: {row['snippet']}")
        else:
            print("    <metadata missing>")
        print()


if __name__ == "__main__":
    main()

