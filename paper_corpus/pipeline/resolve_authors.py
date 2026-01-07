"""
Phase-2 author identity resolution logic (v1.2).

Adds:
- ORCID-aware name similarity relations (v1.1)
- Co-author overlap evidence + relations (v1.2)

Does NOT:
- change identity membership rules
- resolve ORCID conflicts
"""

from collections import defaultdict
from difflib import SequenceMatcher


NAME_SIMILARITY_THRESHOLD = 0.85
COAUTHOR_OVERLAP_THRESHOLD = 0.10   # conservative
ORCID_CONFLICT_STRENGTH_CAP = 0.95  # UX cap only


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------

def name_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def classify_relation(a_orcid, b_orcid, base: str) -> str:
    """
    Classify relation type with ORCID context.
    """
    if a_orcid and b_orcid and a_orcid != b_orcid:
        return f"{base}_orcid_conflict"
    if a_orcid or b_orcid:
        return f"{base}_orcid_unknown"
    return f"{base}_no_orcid"


def jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 0.0
    return len(a & b) / len(a | b)


# ---------------------------------------------------------------------
# Resolver
# ---------------------------------------------------------------------

def resolve_authors_v1(corpus_conn, identity_store, run_id):
    # ------------------------------------------------------------
    # Load authors
    # ------------------------------------------------------------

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
    # Build co-author sets (once)
    # ------------------------------------------------------------

    coauthor_rows = corpus_conn.execute(
        """
        SELECT pa1.author_id AS author_id,
               pa2.author_id AS coauthor_id
        FROM paper_authors pa1
        JOIN paper_authors pa2
          ON pa1.paper_id = pa2.paper_id
         AND pa1.author_id != pa2.author_id
        """
    ).fetchall()

    coauthors = defaultdict(set)
    for r in coauthor_rows:
        coauthors[r["author_id"]].add(r["coauthor_id"])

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
    # Step 3: Name similarity relations (unchanged logic, v1.1)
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

            relation_type = classify_relation(
                a["orcid"], b["orcid"], "name_similar"
            )

            strength = (
                min(sim, ORCID_CONFLICT_STRENGTH_CAP)
                if "orcid_conflict" in relation_type
                else sim
            )

            identity_store.add_identity_relation(
                ida,
                idb,
                relation_type=relation_type,
                strength=strength,
                details={
                    "a": a["normalized_name"],
                    "b": b["normalized_name"],
                },
            )

    # ------------------------------------------------------------
    # Step 4: Co-author overlap relations (NEW)
    # ------------------------------------------------------------


    # Identify "suspicious" author pairs
    suspicious_pairs = set()

    for i, a in enumerate(authors):
        for b in authors[i + 1 :]:
            # Condition 1: high name similarity
            sim = name_similarity(
                a["normalized_name"],
                b["normalized_name"],
            )
            if sim >= NAME_SIMILARITY_THRESHOLD:
                suspicious_pairs.add((a["author_id"], b["author_id"]))
                continue

            # Condition 2: at least one ORCID missing
            if not a["orcid"] or not b["orcid"]:
                suspicious_pairs.add((a["author_id"], b["author_id"]))

    # Compute co-author overlap ONLY for suspicious pairs
    for aid, bid in suspicious_pairs:
        ca = coauthors.get(aid, set())
        cb = coauthors.get(bid, set())

        overlap = jaccard(ca, cb)
        if overlap < COAUTHOR_OVERLAP_THRESHOLD:
            continue

        ida = identity_for_author[aid]
        idb = identity_for_author[bid]
        if ida == idb:
            continue

        # Fetch ORCIDs for relation typing
        a = next(x for x in authors if x["author_id"] == aid)
        b = next(x for x in authors if x["author_id"] == bid)

        relation_type = classify_relation(
            a["orcid"], b["orcid"], "coauthor_overlap"
        )

        identity_store.add_identity_relation(
            ida,
            idb,
            relation_type=relation_type,
            strength=overlap,
            details={
                "overlap": overlap,
                "a_coauthors": len(ca),
                "b_coauthors": len(cb),
            },
        )

        # Evidence for each identity
        identity_store.add_evidence(
            ida,
            evidence_type="coauthor_overlap",
            author_id=aid,
            evidence_value=bid,
            strength=overlap,
            source="corpus",
            details={"other_author_id": bid},
        )

        identity_store.add_evidence(
            idb,
            evidence_type="coauthor_overlap",
            author_id=bid,
            evidence_value=aid,
            strength=overlap,
            source="corpus",
            details={"other_author_id": aid},
        )

