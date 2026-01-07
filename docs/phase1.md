# Phase 1 Contract: Corpus Ingestion

## Purpose

Phase 1 exists to **ingest and preserve research-paper facts and provenance**
without making identity, correctness, or authority judgments.

At this phase, the system prioritizes:

- completeness over correctness
- traceability over interpretation
- reversibility over optimization

All downstream reasoning, resolution, and interpretation is explicitly deferred
to later phases.

---

## Scope

Phase 1 covers:

- ingestion of papers from BibTeX
- optional enrichment from external metadata sources
- persistent storage of papers, authors, and relationships
- basic inspection and query of stored facts

Phase 1 does **not** attempt to answer questions of identity, authorship
equivalence, or metadata authority.

---

## Guarantees

### Papers

- Every BibTeX entry results in **at least one paper record**
- Paper identifiers (DOI, OpenAlex ID, Semantic Scholar ID, etc.) are stored as
  *observed facts*, not authoritative truth
- Re-ingestion is idempotent with respect to paper identity
- Conflicting metadata may coexist if observed from different sources

---

### Authors

- Authors are stored as **first-class rows**, not embedded strings
- Author order per paper is preserved
- Multiple author rows may represent the same real person
- No author rows are merged automatically

---

### ORCID

- ORCID values may be stored when observed from external sources
- ORCID is treated strictly as **evidence**, not identity
- ORCID is **never used** in Phase 1 to:
  - merge authors
  - select a canonical author
  - enforce uniqueness
  - suppress duplicates
- Existing ORCID values are never overwritten by later ingestion

---

### External Metadata Sources

- External sources (e.g., OpenAlex, Semantic Scholar) are **optional**
- Ingestion must succeed without any external API access
- External metadata is enrichment, not authority
- Raw payloads may be stored for provenance and later inspection

---

## Ambiguity Policy

Ambiguity is a **first-class outcome** of Phase-1 ingestion.

The system explicitly allows:

- multiple authors with the same name
- multiple authors sharing an ORCID
- a single real person appearing as multiple author rows
- conflicting metadata across sources

Ambiguity is preserved intentionally to allow later resolution.

---

## Persistence and Reversibility

Phase 1 guarantees that:

- no destructive updates are performed based on inference
- new evidence may be added, but existing evidence is not removed
- no irreversible identity or authority decisions are made
- all downstream interpretation can be reconstructed from stored facts

---

## Explicit Non-Goals

Phase 1 explicitly does **not**:

- resolve author identity
- merge authors across papers
- enforce ORCID uniqueness
- choose authoritative metadata
- infer correctness or confidence thresholds
- collapse or deduplicate based on heuristics
- delete conflicting or redundant evidence

Any code that performs these actions is **out of scope for Phase 1**.

---

## Phase Boundary

Any logic that:

- merges author records
- introduces canonical author identities
- enforces identity constraints
- treats ORCID as authoritative
- selects or suppresses metadata based on confidence

belongs to **Phase 2 or later** and must not be introduced into Phase-1
ingestion paths.

---

## Summary

Phase 1 establishes a **stable, lossless ingestion spine**.

It answers the question:

> *“What information do we have, and where did it come from?”*

It deliberately does **not** answer:

> *“What does this information mean?”*

