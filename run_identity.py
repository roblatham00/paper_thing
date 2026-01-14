#!/usr/bin/env python3

"""
Phase-2 identity pipeline runner.

This script:
- opens corpus.db (read-only)
- opens identity.db
- runs a resolution strategy
"""

import argparse
import sqlite3

from paper_corpus.store.identity import IdentityStore
from paper_corpus.pipeline.resolve_authors import resolve_authors_v1


DEFAULT_STRATEGY = "author_identity_v1_orcid"
DEFAULT_NOTES = "Singleton identities + ORCID grouping only"


def main():
    parser = argparse.ArgumentParser(
        description="Resolve author identities"
    )
    parser.add_argument("--corpus-db", default="corpus.db")
    parser.add_argument("--identity-db", default="identity.db")
    parser.add_argument("--strategy", default=DEFAULT_STRATEGY)
    parser.add_argument("--notes", default=DEFAULT_NOTES)
    args = parser.parse_args()

    # ------------------------------------------------------------
    # Open corpus DB (read-only)
    # ------------------------------------------------------------

    corpus = sqlite3.connect(
        f"file:{args.corpus_db}?mode=ro",
        uri=True,
    )
    corpus.row_factory = sqlite3.Row

    # ------------------------------------------------------------
    # Open identity DB
    # ------------------------------------------------------------

    identity = IdentityStore(args.identity_db)

    run_id = identity.start_run(
        strategy=args.strategy,
        notes=args.notes,
    )

    # ------------------------------------------------------------
    # Run resolution
    # ------------------------------------------------------------

    resolve_authors_v1(
        corpus_conn=corpus,
        identity_store=identity,
        run_id=run_id,
    )

    # ------------------------------------------------------------
    # Finalize
    # ------------------------------------------------------------

    identity.complete_run(run_id)

    corpus.close()
    identity.close()

    print(f"Identity resolution complete (run_id={run_id})")


if __name__ == "__main__":
    main()

