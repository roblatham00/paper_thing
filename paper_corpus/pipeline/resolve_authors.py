"""
Phase-2 author identity resolution logic (v1.1).

Adds:
- ORCID-aware name similarity relation types

Does NOT:
- change identity membership rules
- resolve ORCID conflicts
"""

from collections import defaultdict
from difflib import SequenceMatcher


NAME_SIMILARITY_THRESHOLD = 0.85
ORCID_CONFLICT_STRENGTH_CAP = 0.95  # UX cap, not semantic


def name_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def classify_name_relation(a_orcid, b_orcid) -> str:
    """
    Determine relation type based on ORCID context.
    """
    if a_orcid and b_orcid and a_orcid != b_orcid:
        return "name_similar_orcid_conflict"
    if a_orcid or b_orcid:
        return "name_similar_orcid_unknown"
    return "name_similar_no_orcid"


def resolve_authors_v1(corpus_conn, identity_store, run_id):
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
    # Step 1: ORCID grouping (unchanged)
    # ------------------------------------------------------------

    by_orcid = defaultdict(list)
    for a in authors:
        if a["orcid"]:
            by_orcid[a["orcid"]].append(a)

    identity_for_author = {}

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

            identity_for_author[a["author_id"]] = identity_id

    # ------------------------------------------------------------
    # Step 2: Singleton identities (unchanged)
    # ------------------------------------------------------------

    for a in authors:
        if a["author_id"] in identity_for_author:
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

        identity_for_author[a["author_id"]] = identity_id

    # ------------------------------------------------------------
    # Step 3: Name similarity evidence + ORCID-aware relations
    # ------------------------------------------------------------

    for i, a in enumerate(authors):
        for b in authors[i + 1 :]:
            sim = name_similarity(
                a["normalized_name"],
                b["normalized_name"],
            )

            if sim < NAME_SIMILARITY_THRESHOLD:
                continue

            ida = identity_for_author[a["author_id"]]
            idb = identity_for_author[b["author_id"]]

            if ida == idb:
                continue

            relation_type = classify_name_relation(
                a["orcid"],
                b["orcid"],
            )

            # Cap strength for ORCID conflict (UX choice)
            strength = (
                min(sim, ORCID_CONFLICT_STRENGTH_CAP)
                if relation_type == "name_similar_orcid_conflict"
                else sim
            )

            # Evidence for each identity
            identity_store.add_evidence(
                ida,
                evidence_type="name_similarity",
                author_id=a["author_id"],
                evidence_value=b["normalized_name"],
                strength=strength,
                source="heuristic",
                details={
                    "other_author_id": b["author_id"],
                    "relation_type": relation_type,
                },
            )

            identity_store.add_evidence(
                idb,
                evidence_type="name_similarity",
                author_id=b["author_id"],
                evidence_value=a["normalized_name"],
                strength=strength,
                source="heuristic",
                details={
                    "other_author_id": a["author_id"],
                    "relation_type": relation_type,
                },
            )

            # Cross-identity relation
            identity_store.add_identity_relation(
                ida,
                idb,
                relation_type=relation_type,
                strength=strength,
                details={
                    "a": a["normalized_name"],
                    "b": b["normalized_name"],
                    "a_orcid": a["orcid"],
                    "b_orcid": b["orcid"],
                },
            )

