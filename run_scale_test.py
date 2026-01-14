#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import sqlite3
import time
from pathlib import Path

from paper_corpus.store.faiss_index import FaissIndex

import run_pipeline


def format_bytes(num_bytes: int) -> str:
    mb = num_bytes / (1024 * 1024)
    return f"{num_bytes} bytes ({mb:.2f} MB)"


def fetch_count(conn: sqlite3.Connection, query: str, params: tuple = ()) -> int:
    row = conn.execute(query, params).fetchone()
    return int(row[0]) if row else 0


def resolve_paths(args: argparse.Namespace) -> dict[str, Path]:
    base = Path(args.db_dir)
    corpus_db = Path(args.corpus_db) if args.corpus_db else base / "corpus.db"
    identity_db = Path(args.identity_db) if args.identity_db else base / "identity.db"
    embeddings_db = (
        Path(args.embeddings_db)
        if args.embeddings_db
        else base / "embeddings.db"
    )
    index_path = (
        Path(args.index_path)
        if args.index_path
        else base / "faiss/abstracts_specter2.faiss"
    )

    return {
        "base": base,
        "corpus_db": corpus_db,
        "identity_db": identity_db,
        "embeddings_db": embeddings_db,
        "index_path": index_path,
        "id_map": index_path.with_suffix(".ids.npy"),
    }


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def time_step(label: str, fn) -> float:
    start = time.perf_counter()
    fn()
    duration = time.perf_counter() - start
    print(f"[TIME] {label}: {duration:.2f}s")
    return duration


def run_pipeline_steps(args: argparse.Namespace, paths: dict[str, Path]) -> dict[str, float]:
    durations: dict[str, float] = {}

    if not args.skip_ingest:
        print("[1/4] Ingesting BibTeX")
        durations["ingest"] = time_step(
            "ingest",
            lambda: run_pipeline.run_ingest(args, str(paths["corpus_db"])),
        )

    if not args.skip_identity:
        print("[2/4] Resolving identities")
        durations["identity"] = time_step(
            "identity",
            lambda: run_pipeline.run_identity(
                args,
                str(paths["corpus_db"]),
                str(paths["identity_db"]),
            ),
        )

    if not args.skip_embed:
        print("[3/4] Embedding abstracts")
        durations["embed"] = time_step(
            "embed",
            lambda: run_pipeline.run_embed(
                args,
                str(paths["corpus_db"]),
                str(paths["embeddings_db"]),
            ),
        )

    if not args.skip_index:
        print("[4/4] Building FAISS index")
        durations["index"] = time_step(
            "index",
            lambda: run_pipeline.run_index(
                args,
                str(paths["embeddings_db"]),
                str(paths["index_path"]),
            ),
        )

    return durations


def report_corpus(corpus_db: Path) -> dict[str, int]:
    conn = sqlite3.connect(corpus_db)
    counts = {
        "papers": fetch_count(conn, "SELECT COUNT(*) FROM papers"),
        "abstracts": fetch_count(conn, "SELECT COUNT(*) FROM paper_abstracts"),
        "authors": fetch_count(conn, "SELECT COUNT(*) FROM authors"),
        "paper_authors": fetch_count(
            conn, "SELECT COUNT(*) FROM paper_authors"
        ),
        "references": fetch_count(
            conn, "SELECT COUNT(*) FROM paper_references"
        ),
    }
    conn.close()
    return counts


def report_identity(identity_db: Path) -> dict[str, int]:
    conn = sqlite3.connect(identity_db)
    counts = {
        "runs": fetch_count(conn, "SELECT COUNT(*) FROM resolution_run"),
        "identities": fetch_count(
            conn, "SELECT COUNT(*) FROM author_identity"
        ),
        "members": fetch_count(
            conn, "SELECT COUNT(*) FROM author_identity_member"
        ),
        "evidence": fetch_count(
            conn, "SELECT COUNT(*) FROM identity_evidence"
        ),
        "relations": fetch_count(
            conn, "SELECT COUNT(*) FROM identity_relation"
        ),
    }
    conn.close()
    return counts


def report_embeddings(embeddings_db: Path, model: str) -> int:
    conn = sqlite3.connect(embeddings_db)
    count = fetch_count(
        conn,
        "SELECT COUNT(*) FROM abstract_embeddings WHERE model = ?",
        (model,),
    )
    conn.close()
    return count


def report_faiss(index_path: Path, dim: int) -> int:
    index = FaissIndex(dim=dim, index_path=index_path)
    index.load()
    return index.index.ntotal if index.index is not None else 0


def report_sizes(paths: dict[str, Path]) -> dict[str, int]:
    sizes = {}
    for key in ["corpus_db", "identity_db", "embeddings_db", "index_path", "id_map"]:
        path = paths[key]
        if path.exists():
            sizes[key] = path.stat().st_size
    return sizes


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run a scale test with timing and size metrics"
    )
    parser.add_argument("--bibtex", default="ross_proceedings.bib")
    parser.add_argument(
        "--db-dir",
        default=".",
        help="Base directory for derived DBs/artifacts",
    )
    parser.add_argument("--corpus-db")
    parser.add_argument("--identity-db")
    parser.add_argument("--embeddings-db")
    parser.add_argument("--index-path")
    parser.add_argument(
        "--openalex-email",
        default=os.environ.get("OPENALEX_EMAIL", run_pipeline.DEFAULT_OPENALEX_EMAIL),
    )
    parser.add_argument(
        "--s2-api-key",
        default=os.environ.get("SEMANTICSCHOLAR_API_KEY"),
    )
    parser.add_argument(
        "--no-s2",
        action="store_true",
        help="Disable Semantic Scholar lookups",
    )
    parser.add_argument("--model", default="allenai/specter2_base")
    parser.add_argument("--dim", type=int, default=768)
    parser.add_argument("--device")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--max-tokens", type=int, default=512)
    parser.add_argument(
        "--all-abstracts",
        action="store_true",
        help="Embed all abstracts, not just selected ones",
    )
    parser.add_argument(
        "--overwrite-index",
        action="store_true",
        help="Overwrite an existing FAISS index",
    )
    parser.add_argument("--strategy", default=run_pipeline.DEFAULT_STRATEGY)
    parser.add_argument("--notes", default=run_pipeline.DEFAULT_NOTES)
    parser.add_argument("--skip-ingest", action="store_true")
    parser.add_argument("--skip-identity", action="store_true")
    parser.add_argument("--skip-embed", action="store_true")
    parser.add_argument("--skip-index", action="store_true")

    args = parser.parse_args()
    paths = resolve_paths(args)

    ensure_parent(paths["corpus_db"])
    ensure_parent(paths["identity_db"])
    ensure_parent(paths["embeddings_db"])
    ensure_parent(paths["index_path"])

    print("== Scale test ==")
    print(f"BibTeX: {args.bibtex}")
    print(f"Model: {args.model}")
    print(f"Output base: {paths['base']}")

    durations = run_pipeline_steps(args, paths)

    print("\n== Counts ==")
    if paths["corpus_db"].exists():
        corpus_counts = report_corpus(paths["corpus_db"])
        for key, value in corpus_counts.items():
            print(f"corpus.{key}: {value}")

    if paths["identity_db"].exists():
        identity_counts = report_identity(paths["identity_db"])
        for key, value in identity_counts.items():
            print(f"identity.{key}: {value}")

    if paths["embeddings_db"].exists():
        embeddings_count = report_embeddings(
            paths["embeddings_db"], args.model
        )
        print(f"embeddings.count: {embeddings_count}")

    if paths["index_path"].exists():
        index_count = report_faiss(paths["index_path"], args.dim)
        print(f"faiss.count: {index_count}")

    print("\n== Sizes ==")
    for key, size in report_sizes(paths).items():
        print(f"{key}: {format_bytes(size)}")

    if durations:
        print("\n== Timings ==")
        for key, value in durations.items():
            print(f"{key}: {value:.2f}s")


if __name__ == "__main__":
    main()
