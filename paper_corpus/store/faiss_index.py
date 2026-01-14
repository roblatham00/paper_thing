from __future__ import annotations

import faiss
import numpy as np
from pathlib import Path


class FaissIndex:
    """
    Thin wrapper around a FAISS index for abstract embeddings.

    Responsibilities:
      - manage FAISS index lifecycle
      - maintain mapping from FAISS ids -> abstract_id
      - perform similarity search

    Assumes embeddings are already L2-normalized.
    """

    def __init__(
        self,
        dim: int,
        index_path: str | Path,
    ):
        self.dim = dim
        self.index_path = Path(index_path)

        self.index: faiss.Index | None = None
        self.abstract_ids: list[int] = []

    # ------------------------------------------------------------
    # Index creation / loading
    # ------------------------------------------------------------

    def create(self):
        """
        Create a new exact inner-product index.
        """
        self.index = faiss.IndexFlatIP(self.dim)
        self.abstract_ids = []

    def load(self):
        """
        Load an index from disk.
        """
        self.index = faiss.read_index(str(self.index_path))
        self._load_id_map()

    def save(self):
        """
        Persist index and ID map to disk.
        """
        if self.index is None:
            raise RuntimeError("Index not initialized")

        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self.index_path))
        self._save_id_map()

    def exists(self) -> bool:
        return self.index_path.exists()

    # ------------------------------------------------------------
    # Adding embeddings
    # ------------------------------------------------------------

    def add(
        self,
        abstract_ids: list[int],
        embeddings: np.ndarray,
    ):
        """
        Add embeddings to the index.

        embeddings shape: (N, dim)
        """
        if self.index is None:
            raise RuntimeError("Index not initialized")

        if embeddings.ndim != 2 or embeddings.shape[1] != self.dim:
            raise ValueError(
                f"Expected embeddings shape (N, {self.dim})"
            )

        # Ensure float32 (FAISS requirement)
        embeddings = embeddings.astype("float32")

        self.index.add(embeddings)
        self.abstract_ids.extend(abstract_ids)

    # ------------------------------------------------------------
    # Querying
    # ------------------------------------------------------------

    def search(
        self,
        query_embedding: np.ndarray,
        k: int = 10,
    ) -> list[tuple[int, float]]:
        """
        Search for k nearest neighbors.

        Returns:
            List of (abstract_id, score)
        """
        if self.index is None:
            raise RuntimeError("Index not initialized")

        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)

        query_embedding = query_embedding.astype("float32")

        scores, indices = self.index.search(query_embedding, k)

        results: list[tuple[int, float]] = []
        for idx, score in zip(indices[0], scores[0]):
            if idx < 0:
                continue
            abstract_id = self.abstract_ids[idx]
            results.append((abstract_id, float(score)))

        return results

    # ------------------------------------------------------------
    # Internal: ID mapping persistence
    # ------------------------------------------------------------

    def _id_map_path(self) -> Path:
        return self.index_path.with_suffix(".ids.npy")

    def _save_id_map(self):
        np.save(self._id_map_path(), np.array(self.abstract_ids))

    def _load_id_map(self):
        path = self._id_map_path()
        if not path.exists():
            raise RuntimeError(
                f"Missing FAISS ID map: {path}"
            )
        self.abstract_ids = np.load(path).astype(int).tolist()

