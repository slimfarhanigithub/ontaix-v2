# ADR 0002: The Parent Tree of Concepts Without a Company Root

Status: Accepted, 2026-12-17.
Requirements: FR-MOD-08, FR-MOD-13, FR-MOD-16, FR-DAT-10. Stories: US-025 (upgrade).
Decisions: D-080, D-104, D-103.

## Context

In Ontaix v1 every concept was born from a parent, and the company cell stood at the end of every line. The parent tree serves three things: the division of a cell on the canvas, lineage, and approval by branch (FR-MOD-05, v1 ADR 0015). The owner removed the company as a principle (D-080): a concept is created directly in an ontology, in one of its domain products. Without the company cell, the first concept of an ontology had no way to be born (D-104).

## Decision

- A concept has a parent or none. The column that holds the parent of a concept stays; it can be empty.
- Nothing replaces the company cell as a root. A concept without a parent appears directly in the region of its domain product on the canvas (D-104, D-103).
- A concept born from another keeps it as its parent. Division on the canvas, lineage and approval by branch keep working on the tree as in v1.
- There is no company object, no company cell and no company table in V2. The v1 `company` table becomes `ontology` (architecture section 5).
- Where a business has several legal entities, "Company" is an ordinary concept with data (D-080).

### Upgrade From v1

The company cell and the relationships that tied every domain to it are not carried (D-080). A concept whose parent was the company cell becomes a top-level concept: its parent is empty, and its birth relationship to the company leaves with the cell (architecture section 5).

```mermaid
flowchart LR
  subgraph v1 [v1]
    c[Company cell] --> a1[Supplier]
    a1 --> b1[Approved supplier]
  end
  subgraph v2 [V2]
    a2[Supplier: no parent] --> b2[Approved supplier]
  end
  v1 -->|upgrade| v2
```

## Consequences

- The canvas scene "a concept without a parent appears in its region" joins the screenshot suite (test plan section 4, suite Canvas).
- The upgrade test proves that no company cell remains and that every concept keeps its domain product (test plan section 4, suite Upgrade from v1).
- Approve a branch (FR-MOD-05) has a branch that may start at a top-level concept.

## Open Points

- The kit does not say whether a concept's parent must sit in the same domain product, or the same ontology, as the concept, nor whether a concept reused by reference (ADR 0003) can be a parent. The contracts should not allow more than v1 allowed until a decision is written in `docs/07`.
