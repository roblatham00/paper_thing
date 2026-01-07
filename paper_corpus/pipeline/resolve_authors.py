"""
Phase-2 author identity resolution logic.

This module contains NO file I/O and NO CLI logic.
It operates purely on:
  - a corpus DB connection (read-only)
  - an IdentityStore (write-only)
"""

from collections import defaultdict


def resolve_authors_v0(corpus_conn, identity_store, run_id):
    """
    Phase-2 v0 resolution strategy:

    Rules:
    - Every author row gets an identity (singleton baseline)
    - Authors with the same non-null ORCID are grouped
    - No name-only or co-author merging
    """

    rows = corpus_conn.execute(
        """
        SELECT author_id, name, normalized_name, orcid
        FROM authors
        """
    ).fetchall()

    authors = [
        {
            "author_id": r["author_id"],
            "name": r["name"],
            "normalized_name": r["normalized_name"],
            "orcid": r["orcid"],
        }
        for r in rows
    ]

    # ------------------------------------------------------------
    # Group by ORCID
    # ------------------------------------------------------------

    by_orcid = defaultdict(list)
    for a in authors:
        if a["orcid"]:
            by_orcid[a["orcid"]].append(a)

    assigned = set()

    # ------------------------------------------------------------
    # Create identities for ORCID groups
    # ------------------------------------------------------------

    for orcid, group in by_orcid.items():
        identity_id = identity_store.create_identity(
            run_id,
            label=f"ORCID {orcid}",
            confidence=0.9 if len(group) > 1 else 0.8,
        )

        for a in group:
            identity_store.add_identity_member(
                identity_id,
                author_id=a["author_id"],
                confidence=0.9,
            )

            identity_store.add_evidence(
                identity_id,
                evidence_type="orcid_match",
                author_id=a["author_id"],
                evidence_value=orcid,
                strength=0.9,
                source="corpus",
            )

            assigned.add(a["author_id"])

    # ------------------------------------------------------------
    # Create singleton identities for remaining authors
    # ------------------------------------------------------------

    for a in authors:
        if a["author_id"] in assigned:
            continue

        identity_id = identity_store.create_identity(
            run_id,
            label=a["name"],
            confidence=0.5,
        )

        identity_store.add_identity_member(
            identity_id,
            author_id=a["author_id"],
            confidence=0.5,
        )

        identity_store.add_evidence(
            identity_id,
            evidence_type="singleton",
            author_id=a["author_id"],
            evidence_value=a["normalized_name"],
            strength=0.5,
            source="corpus",
        )

