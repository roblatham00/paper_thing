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

## Guarantees

Phase 2 guarantees that:

- Phase-1 records are never modified or deleted
- Identity assignments are explicit and reversible
- Every identity grouping has associated evidence
- Evidence provenance is preserved
- Conflicting or competing identity hypothe

