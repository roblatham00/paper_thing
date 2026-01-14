#!/usr/bin/env python3

import argparse
import os

from paper_corpus.ingest.semantic_scholar import SemanticScholarClient
from paper_corpus.ingest.openalex import OpenAlexClient
from paper_corpus.pipeline.ingest_bibtex import ingest_bibtex
from paper_corpus.store.corpus import SQLiteStore


DEFAULT_OPENALEX_EMAIL = "rross@anl.gov"


def main():
    parser = argparse.ArgumentParser(
        description="Ingest BibTeX entries into the corpus"
    )
    parser.add_argument("--bibtex", default="refs.bib")
    parser.add_argument("--corpus-db", default="corpus.db")
    parser.add_argument(
        "--openalex-email",
        default=os.environ.get("OPENALEX_EMAIL", DEFAULT_OPENALEX_EMAIL),
        help="Email passed to OpenAlex requests",
    )
    parser.add_argument(
        "--s2-api-key",
        default=os.environ.get("SEMANTICSCHOLAR_API_KEY"),
        help="Semantic Scholar API key (optional)",
    )
    parser.add_argument(
        "--no-s2",
        action="store_true",
        help="Disable Semantic Scholar lookups",
    )
    args = parser.parse_args()

    s2_client = None if args.no_s2 else SemanticScholarClient(args.s2_api_key)
    oa_client = OpenAlexClient(email=args.openalex_email)
    store = SQLiteStore(args.corpus_db)

    ingest_bibtex(args.bibtex, s2_client, oa_client, store)

    store.close()
    print("Ingestion complete.")


if __name__ == "__main__":
    main()

