#!/usr/bin/env python3

"""
Phase-2 identity pipeline runner.

This script:
- opens corpus.db (read-only)
- opens identity.db
- runs a resolution strategy
"""

import sqlite3
from paper_corpus.store.identity import IdentityStore
from paper_corpus.pipeline.resolve_authors import resolve_authors_v0


CORPUS_DB = "corpus.db"
IDENTITY_DB = "identity.db"


def main():
    # ------------------------------------------------------------
    # Open corpus DB (read-only)
    # ------------------------------------------------------------

    corpus = sqlite3.connect(
        f"file:{CORPUS_DB}?mode=ro",
        uri=True,
    )
    corpus.row_factory = sqlite3.Row

    # ------------------------------------------------------------
    # Open identity DB
    # ------------------------------------------------------------

    identity = IdentityStore(IDENTITY_DB)

    run_id = identity.start_run(
        strategy="author_identity_v0_orcid",
        notes="Singleton identities + ORCID grouping only",
    )

    # ------------------------------------------------------------
    # Run resolution
    # ------------------------------------------------------------

    resolve_authors_v0(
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

