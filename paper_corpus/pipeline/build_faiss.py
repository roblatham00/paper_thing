from __future__ import annotations

import sqlite3
import numpy as np
from pathlib import Path

from paper_corpus.store.faiss_index import FaissIndex


def _load_embeddings(
    embeddings_db: str,
    model_name: str,
):
    """
    Load embeddings for a given model from SQLite.

    Returns:
        (abstract_ids, embeddings)
    """
    conn = sqlite3.connect(embeddings_db)
    conn.row_factory = sqlite3.Row

    cur = conn.execute(
        """
        SELECT abstract_id, vector
        FROM abstract_embeddings
        WHERE model = ?
        ORDER BY abstract_id
        """,
        (model_name,),
    )

    abstract_ids: list[int] = []
    vectors: list[np.ndarray] = []

    for row in cur:
        abstract_ids.append(row["abstract_id"])
        vectors.append(
            np.frombuffer(row["vector"], dtype=np.float32)
        )

    conn.close()

    if not vectors:
        raise RuntimeError(
            f"No embeddings found for model '{model_name}'"
        )

    embeddings = np.vstack(vectors)
    return abstract_ids, embeddings


def build_faiss_index(
    embeddings_db: str,
    model_name: str,
    index_path: str,
    dim: int,
    overwrite: bool = False,
):
    """
    Build a FAISS index from stored embeddings.

    Args:
        embeddings_db: path to embeddings SQLite DB
        model_name: embedding model name (e.g. specter2)
        index_path: output FAISS index path
        dim: embedding dimensionality
        overwrite: whether to overwrite an existing index
    """
    index_path = Path(index_path)

    if index_path.exists() and not overwrite:
        raise RuntimeError(
            f"FAISS index already exists: {index_path} "
            "(use overwrite=True)"
        )

    print(f"[FAISS] Loading embeddings for model '{model_name}'")
    abstract_ids, embeddings = _load_embeddings(
        embeddings_db, model_name
    )

    print(f"[FAISS] Loaded {len(abstract_ids)} embeddings")

    index = FaissIndex(
        dim=dim,
        index_path=index_path,
    )

    index.create()
    index.add(abstract_ids, embeddings)
    index.save()

    print(
        f"[FAISS] Index written to {index_path} "
        f"({len(abstract_ids)} vectors)"
    )

