# Phase 2 Contract: Identity Modeling and Resolution

## Purpose

Phase 2 introduces **explicit identity modeling** on top of Phase-1 ingestion.

The goal of Phase 2 is to group Phase-1 records into **hypothesized real-world
entities** (e.g., authors) while preserving all original facts, ambiguity,
and provenance.

Phase 2 prioritizes:

- inspectability over automation
- reversibility over correctness
- evidence over authority
- transparency over convenience

Phase 2 does **not** replace Phase-1 ingestion; it builds on it.

---

## Scope

Phase 2 covers:

- creation of explicit identity objects (e.g., author identities)
- association of Phase-1 rows with identities
- recording evidence supporting identity claims
- assigning confidence or justification to identity groupings
- querying identities and their supporting evidence

Phase 2 does **not** modify Phase-1 ingestion behavior.

---

## Core Concepts

### Identity

An **identity** is a *hypothesis* that multiple Phase-1 records refer to the
same real-world entity.

Identities are:

- explicit
- revisable
- non-authoritative
- supported by evidence

Identities are **not facts**.

---

### Evidence

Evidence is any observed signal that may support (or weaken) an identity claim.

Examples include:

- ORCID values
- normalized name similarity
- co-author overlap
- publication venue overlap
- temporal continuity of publications
- external source assertions

Evidence is:

- additive
- inspectable
- non-destructive

No single piece of evidence is authoritative.

---

## Identity Handling Rules

Phase-2 identity resolution follows these **non-negotiable rules**:

1. **Identity creation and identity membership are separate concerns**
   - Identities may exist with one or many member rows
   - Membership is always explicit and evidence-backed

2. **Identity hypotheses may overlap in evidence**
   - Multiple identities may reference similar or identical evidence
   - Evidence overlap does not imply identity equivalence

3. **Identity assignments are never destructive**
   - Phase-1 rows are never merged, deleted, or rewritten
   - Identity membership can be revised in later runs

4. **All identity decisions must be explainable**
   - Every membership must be supported by recorded evidence
   - “Implicit” or heuristic-only identity assignment is prohibited

---

## Conflict Handling Rules

### ORCID Handling

ORCID is treated as **strong but non-authoritative evidence**.

The following rules apply:

- Matching ORCIDs provide strong positive evidence for identity
- Missing ORCID is neutral (neither positive nor negative)
- **Conflicting ORCIDs block automatic identity merging**
- ORCID conflicts are never resolved automatically
- ORCID is never used as a primary key or uniqueness constraint

An ORCID conflict does **not** prevent identity analysis — it prevents
automatic collapse.

---

### Name Similarity Handling

- Normalized name similarity provides weak to moderate positive evidence
- Name similarity alone is never sufficient to assert identity
- Name similarity may contribute to identity confidence but cannot override
  ORCID conflicts

---

### Co-Author Evidence Handling

Co-author overlap is treated as **contextual supporting evidence**.

Rules:

- Co-author overlap may increase confidence in an identity hypothesis
- Co-author overlap may strengthen membership confidence
- Co-author overlap **cannot create an identity by itself**
- Co-author overlap **cannot override ORCID conflicts**
- Zero co-author overlap does not disprove identity

Co-author evidence is used to *refine*, not *drive*, identity decisions.

---

### Conflicting Evidence Policy

When strong evidence signals conflict (e.g., same name and high co-author
overlap but conflicting ORCIDs):

- Separate identities must be maintained
- The conflict must be recorded explicitly as evidence
- Ambiguity must remain visible and inspectable
- No automatic resolution is permitted

Conflicts are treated as **first-class data**, not errors.

---

## Guarantees

Phase 2 guarantees that:

- Phase-1 records are never modified or deleted
- Identity assignments are explicit and reversible
- Every identity grouping has associated evidence
- Evidence provenance is preserved
- Conflicting or competing identity hypotheses are allowed
- Identity hypotheses may evolve over time

---

## Persistence and Reversibility

Phase 2 ensures that:

- identity assignments can be revised or removed
- evidence can be added without invalidating prior decisions
- no irreversible merges occur
- downstream analyses can be reconstructed from stored evidence

Identity resolution is treated as a **versioned, inspectable process**.

---

## Explicit Non-Goals

Phase 2 explicitly does **not**:

- automatically merge Phase-1 records
- delete or suppress Phase-1 data
- enforce global canonical identities
- assume identity correctness
- rely on a single authoritative signal
- make irreversible decisions
- guarantee that identities are “true”

Any logic that performs these actions is out of scope.

---

## Phase Boundary

Any logic that:

- treats identity as fact rather than hypothesis
- overwrites Phase-1 evidence
- enforces ORCID or name uniqueness
- silently merges records
- hides ambiguity

is **out of scope for Phase 2** and must be treated as a later phase.

---

## Summary

Phase 2 introduces **identity as a first-class, inspectable hypothesis**.

It answers the question:

> *“Which records might refer to the same real-world entity, and why?”*

It deliberately does **not** answer:

> *“Who is this entity, definitively?”*

