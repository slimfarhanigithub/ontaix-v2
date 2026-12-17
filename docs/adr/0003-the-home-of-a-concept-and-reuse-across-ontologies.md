# ADR 0003: The Home of a Concept and Reuse Across Ontologies

Status: Accepted, 2026-12-17.
Requirements: FR-MOD-17, FR-MOD-18, FR-MOD-19, FR-CAP-09, FR-CAP-10, FR-KNW-07, FR-REL-03, FR-APP-07, S6.
Decisions: D-036, D-046, D-081, A-038.

## Context

An organization can hold several ontologies (D-034). Several ontologies must not become several truths: that is the reason the product exists (D-036). A concept such as Supplier is needed by procurement and by finance, and it must have one definition.

## Decision

### One Home

A concept row belongs to one ontology and one domain product: its home (architecture section 5, group Ontologies). Another ontology reuses it through a `concept_reference`. The reference holds no definition. The reusing ontology can add its own relationships and bindings to the concept, never a second definition (FR-MOD-17).

### Refusal of a Second Definition

The `model` service refuses to approve a concept whose label or alias already has a home in the organization. When a proposal would define such a concept (same label, alias or definition), the system offers reuse (FR-MOD-18). The outcome is reuse, or two concepts under distinct names decided by a Governor. Keeping a separate definition is a conflict for a Governor (FR-CAP-09). A conflict blocks only the element it touches (D-081).

The retrieval index (ADR 0033) finds a statement's match to a concept that already has a home, and a duplicate to its original.

### Release Dependency

A domain product that reuses a concept goes Live only when that concept is Live in its home (FR-MOD-17). The release check "every reused concept Live in its home" is one of the checks of FR-REL-03. `release_dependency` records the home release each reused concept was tested with. When a home release goes Live, a job re-checks every release that reuses its concepts; a failure marks the dependent "at risk" and notifies its Owner, and never changes it silently (architecture section 6.4).

### Joins Across Ontologies

Across two ontologies, the only join points are the concepts they share by reference or by an approved equivalence ("equivalent to", FR-MOD-01). Where they share none, Ask answers within each ontology and returns the typed result "cannot join" (D-046, FR-APP-07, S6).

### Upgrade From v1

Duplicates found by the upgrade of a v1 database are raised as conflicts, never merged silently (architecture section 5).

```mermaid
flowchart LR
  subgraph Procurement
    s[Supplier: home]
  end
  subgraph Finance
    r[Reference to Supplier] -.->|no definition| s
    r --> inv[Invoice]
  end
```

## Consequences

- The ontology definition (ADR 0019) carries `conceptReferences`, each naming the home by name.
- The impact of a candidate release lists the ontologies that reuse its concepts (FR-REL-04).
- The gate suite "One home" proves that a second definition of Supplier ends as reuse or as a conflict.

## Open Points

- The kit says a concept is reused "at its Live release" and that `release_dependency` records the home release a dependent was tested with. It does not say whether, at run time, the reusing ontology reads the definition from the home's current Live release or from the home release pinned in its own release. Architecture section 6.4 step 6 (re-check on each home release) suggests the first; the release catalog design (ADR 0009) should state it.
