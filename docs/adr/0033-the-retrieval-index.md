# ADR 0033: The Retrieval Index

Status: Accepted, 2026-12-17.
Requirements: FR-ASK-02, FR-MOD-18, FR-CAP-10, FR-KNW-07, FR-REC-09, FR-DAT-21, NFR-PRV-02.
Decisions: D-059, D-067, A-030.

## Context

Matching a question to a certified definition, a statement to a concept that already has a home, and a duplicate to its original all need similarity, not exact words (D-059). The NVIDIA engine indexes terms with embeddings in PostgreSQL (docs/09 section 9, row "NVIDIA Auto Ontology"). pgvector is a supported extension of the managed PostgreSQL service in use (https://learn.microsoft.com/en-us/azure/postgresql/extensions/how-to-use-pgvector, as cited in docs/09 section 9).

## Decision

### One Index in PostgreSQL

The retrieval index is the `embedding` table in PostgreSQL with pgvector: one row per concept, metric, rule, statement and recommendation, holding type, object, model and vector (architecture section 5, group Retrieval). No extra store. Like every table it carries `tenant_id` under row-level security.

### One Embedding Model

One embedding model serves indexing and questions. Changing it re-indexes: the rows are rebuilt (architecture section 12). The embedding model is a purpose of tier embedding in the model adapter, and a deployment allowed for the organization's data zone serves it (ADR 0034, NFR-PRV-02).

### Uses

| Use | Matches |
|---|---|
| Ask, step one (ADR 0031) | a question to the closest certified metrics and rules |
| Generation from knowledge (ADR 0004) | a statement to a concept that already has a home |
| Duplicates (FR-CAP-10, FR-MOD-18) | a draft to its original |
| Recommendations (FR-REC-09) | a recommendation to its duplicates |

```mermaid
flowchart LR
  q[Question or statement] --> emb[Embedding, same model as the index]
  emb --> idx[(embedding table, pgvector, per tenant)]
  idx --> cand[Closest candidates]
  cand --> llm[Language model picks one or none]
```

Matching is done by the index before any model is called (docs/09 section 5). The index proposes; it never decides: a language model picks among the candidates, and a person approves what changes the model.

### Ownership and Restricted Properties

The `retrieval` module owns the `embedding` table (ADR 0037). A restricted property never enters an embedding, nor the text that is embedded for its concept (FR-DAT-21): the retrieval index holds only what every reader of the ontology may read.

## Consequences

- Step one of Ask is measured: the right metric or rule among the first three proposed for 95% of the certified questions in three wordings (test plan section 5).
- pgvector must be enabled in every environment (A-030).
- A change of embedding model is a re-index job, not a migration of meaning.
