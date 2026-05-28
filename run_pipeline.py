#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

import torch

from paper_corpus.ingest.semantic_scholar import SemanticScholarClient
from paper_corpus.ingest.openalex import OpenAlexClient
from paper_corpus.pipeline.ingest_bibtex import ingest_bibtex
from paper_corpus.pipeline.resolve_authors import resolve_authors_v1
from paper_corpus.pipeline.embed_abstracts import embed_abstracts
from paper_corpus.pipeline.build_faiss import build_faiss_index
from paper_corpus.store.corpus import SQLiteStore
from paper_corpus.store.identity import IdentityStore
from paper_corpus.store.embeddings import EmbeddingStore


DEFAULT_OPENALEX_EMAIL = "rross@anl.gov"
DEFAULT_STRATEGY = "author_identity_v1_orcid"
DEFAULT_NOTES = "Singleton identities + ORCID grouping only"


def choose_device(requested: str | None = None) -> str:
    if requested:
        return requested

    if torch.backends.mps.is_available():
        return "mps"

    if torch.xpu.is_available():
        return "xpu"

    if torch.cuda.is_available():
        return "cuda"

    return "cpu"


def resolve_paths(args: argparse.Namespace) -> dict[str, str]:
    base = Path(args.db_dir)
    corpus_db = args.corpus_db or base / "corpus.db"
    identity_db = args.identity_db or base / "identity.db"
    embeddings_db = args.embeddings_db or base / "embeddings.db"
    index_path = args.index_path or base / "faiss/abstracts_specter2.faiss"

    return {
        "corpus_db": str(corpus_db),
        "identity_db": str(identity_db),
        "embeddings_db": str(embeddings_db),
        "index_path": str(index_path),
    }


def run_ingest(args: argparse.Namespace, corpus_db: str) -> None:
    s2_client = None if args.no_s2 else SemanticScholarClient(args.s2_api_key)
    oa_client = OpenAlexClient(email=args.openalex_email)
    store = SQLiteStore(corpus_db)

    ingest_bibtex(args.bibtex, s2_client, oa_client, store)
    store.close()


def run_identity(args: argparse.Namespace, corpus_db: str, identity_db: str) -> None:
    corpus = sqlite3.connect(
        f"file:{corpus_db}?mode=ro",
        uri=True,
    )
    corpus.row_factory = sqlite3.Row

    identity = IdentityStore(identity_db)
    run_id = identity.start_run(
        strategy=args.strategy,
        notes=args.notes,
    )

    resolve_authors_v1(
        corpus_conn=corpus,
        identity_store=identity,
        run_id=run_id,
    )

    identity.complete_run(run_id)
    corpus.close()
    identity.close()

    print(f"Identity resolution complete (run_id={run_id})")


def run_embed(args: argparse.Namespace, corpus_db: str, embeddings_db: str) -> None:
    device = choose_device(args.device)
    print(f"Using device: {device}")

    corpus = SQLiteStore(corpus_db)
    embeddings = EmbeddingStore(embeddings_db)

    embed_abstracts(
        corpus,
        embeddings,
        model_name=args.model,
        device=device,
        batch_size=args.batch_size,
        max_tokens=args.max_tokens,
        selected_only=not args.all_abstracts,
    )

    embeddings.close()
    corpus.close()


def run_index(args: argparse.Namespace, embeddings_db: str, index_path: str) -> None:
    build_faiss_index(
        embeddings_db=embeddings_db,
        model_name=args.model,
        index_path=index_path,
        dim=args.dim,
        overwrite=args.overwrite_index,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the full paper-corpus pipeline"
    )
    parser.add_argument("--bibtex", default="refs.bib")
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
        default=os.environ.get("OPENALEX_EMAIL", DEFAULT_OPENALEX_EMAIL),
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
    parser.add_argument("--strategy", default=DEFAULT_STRATEGY)
    parser.add_argument("--notes", default=DEFAULT_NOTES)
    parser.add_argument("--skip-ingest", action="store_true")
    parser.add_argument("--skip-identity", action="store_true")
    parser.add_argument("--skip-embed", action="store_true")
    parser.add_argument("--skip-index", action="store_true")

    args = parser.parse_args()
    paths = resolve_paths(args)

    if not args.skip_ingest:
        print("[1/4] Ingesting BibTeX")
        run_ingest(args, paths["corpus_db"])

    if not args.skip_identity:
        print("[2/4] Resolving identities")
        run_identity(
            args,
            paths["corpus_db"],
            paths["identity_db"],
        )

    if not args.skip_embed:
        print("[3/4] Embedding abstracts")
        run_embed(
            args,
            paths["corpus_db"],
            paths["embeddings_db"],
        )

    if not args.skip_index:
        print("[4/4] Building FAISS index")
        run_index(args, paths["embeddings_db"], paths["index_path"])


if __name__ == "__main__":
    main()
