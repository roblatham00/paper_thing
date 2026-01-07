# Phase 2 Contract: Identity Modeling and Resolution (v1.3)

## Purpose

Phase 2 introduces **explicit identity modeling** on top of Phase-1 ingestion.

The goal of Phase 2 is to group Phase-1 records into **hypothesized real-world
entities** (e.g., authors) while preserving **all original facts, ambiguity,
and provenance**.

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
- recording evidence supporting or weakening identity hypotheses
- expressing conflict and ambiguity explicitly
- batch, repeatable identity resolution runs
- querying identities and their supporting evidence

Phase 2 does **not** modify Phase-1 ingestion behavior or data.

---

## Core Concepts

### Identity

An **identity** is a *hypothesis* that multiple Phase-1 records refer to the
same real-world entity.

Identities are:

- explicit  
- revisable  
- non-authoritative  
- evidence-backed  
- versioned by resolution run  

Identities are **not facts**.

Every Phase-1 author row is guaranteed to belong to **at least one identity**
(singleton baseline).

---

### Evidence

Evidence is any observed signal that may support **or weaken** an identity
hypothesis.

Evidence types currently include:

- ORCID matches
- normalized name similarity
- co-author overlap (gated)
- singleton baseline assignment

Evidence is:

- additive  
- inspectable  
- non-destructive  
- contextual  

No single piece of evidence is authoritative.

---

### Identity Relations

Identities may be related to one another through **explicit relations** that
describe similarity, conflict, or tension between hypotheses.

Examples:

- `name_similar_orcid_conflict`
- `name_similar_orcid_unknown`
- `coauthor_overlap_orcid_conflict`
- `coauthor_overlap_no_orcid`

Relations:

- do **not** imply merging  
- exist to surface ambiguity  
- are first-class data  

---

## Identity Handling Rules

Phase-2 identity resolution follows these **non-negotiable rules**:

1. **Identity creation and membership are separate concerns**  
   - Identities may exist with one or many member rows  
   - Membership is always explicit and evidence-backed  

2. **Every Phase-1 author row receives an identity**  
   - Singleton identities form the baseline  
   - Grouping is additive, not required  

3. **Identity hypotheses may overlap in evidence**  
   - Multiple identities may reference similar or identical evidence  
   - Evidence overlap does not imply identity equivalence  

4. **Identity assignments are never destructive**  
   - Phase-1 rows are never merged, deleted, or rewritten  
   - Identity membership can change across runs  

5. **All identity decisions must be explainable**  
   - Every membership and relation must be supported by recorded evidence  
   - Implicit or unrecorded logic is prohibited  

---

## Evidence Handling Rules

### ORCID Handling

ORCID is treated as **strong but non-authoritative evidence**.

Rules:

- Matching ORCIDs provide strong positive evidence  
- Missing ORCID is neutral  
- **Conflicting ORCIDs block automatic identity merging**  
- ORCID conflicts are never resolved automatically  
- ORCID is never a primary key or uniqueness constraint  

ORCID conflict does **not** prevent identity analysis — it prevents collapse.

---

### Name Similarity Handling

- Normalized name similarity provides weak-to-moderate evidence  
- Name similarity alone is never sufficient to assert identity  
- Name similarity may strengthen or weaken hypotheses  
- Name similarity **cannot override ORCID conflicts**

Name similarity is primarily used to **surface ambiguity**, not resolve it.

---

### Co-Author Evidence Handling (Gated)

Co-author overlap is treated as **contextual supporting evidence**, not a
primary identity signal.

#### Gating Rule (Critical)

Co-author overlap is **only computed for author pairs that are already
suspicious**, defined as:

At least one of:
- high name similarity
- at least one missing ORCID

This prevents spurious matches driven by large collaborations or shared labs.

#### Semantics

- Co-author overlap may strengthen or weaken an existing hypothesis  
- Co-author overlap **cannot create an identity**  
- Co-author overlap **cannot override ORCID conflicts**  
- Zero overlap does not disprove identity  

Co-author overlap refines hypotheses; it does not assert them.

---

## Conflict Handling Policy

When strong evidence conflicts (e.g., same name and strong co-author overlap
but conflicting ORCIDs):

- Separate identities must be maintained  
- Conflict must be recorded explicitly  
- Ambiguity must remain visible  
- No automatic resolution is permitted  

Conflicts are treated as **first-class data**, not errors.

---

## Resolution Runs

Identity resolution is performed via **explicit, versioned batch runs**.

Each run records:

- strategy name  
- parameters  
- start and completion time  
- identities created  
- evidence generated  
- relations recorded  

Multiple runs may coexist and be compared.

---

## Guarantees

Phase 2 guarantees that:

- Phase-1 records are never modified or deleted  
- Identity hypotheses are explicit and reversible  
- Evidence is preserved and attributable  
- Conflicts and ambiguity are visible  
- No irreversible merges occur  
- Identity logic is auditable  

---

## Persistence and Reversibility

Phase 2 ensures:

- identity hypotheses can be revised or replaced  
- evidence can be added without invalidating prior runs  
- no decision is irreversible  
- downstream analysis can be reconstructed  

Identity resolution is a **versioned analytical process**, not a cleanup step.

---

## Explicit Non-Goals

Phase 2 explicitly does **not**:

- automatically merge Phase-1 records  
- enforce global canonical identities  
- suppress ambiguity  
- assume ORCID or names are authoritative  
- guarantee identity correctness  
- perform human adjudication  
- “fix” data silently  

Any logic performing these actions is out of scope.

---

## Phase Boundary

Any logic that:

- treats identity as fact rather than hypothesis  
- overwrites Phase-1 data  
- enforces uniqueness constraints  
- hides conflicts  
- silently merges records  

is **out of scope for Phase 2** and belongs to a later phase.

---

## Summary

Phase 2 introduces **identity as a first-class, inspectable hypothesis space**.

It answers:

> *“Which records might refer to the same real-world entity, and why?”*

It deliberately does **not** answer:

> *“Who is this entity, definitively?”*

---

### Status

- Implemented: v1.3  
- Features: ORCID grouping, singleton baseline, name similarity, gated
  co-author overlap, explicit conflict modeling  
- Next logical step: evidence weighting and human review workflows


