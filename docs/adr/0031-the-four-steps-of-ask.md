# ADR 0031: The Four Steps of Ask

Status: Accepted, 2026-12-17.
Requirements: FR-ASK-01 to FR-ASK-08, FR-ASK-12, FR-APP-07, FR-MET-08, FR-VAL-04, FR-GTW-01, NFR-SEC-05, NFR-PRF-03, S1, S2, S6.
Decisions: D-046, D-056, D-058, D-061, D-092.

## Context

Published measures show that a language model writing SQL alone on an enterprise schema is often wrong, that it is far better with a model of the business, and better again when its query is checked against the ontology and it may say that it does not know (docs/09 section 7, with its sources). Ask must say what it cannot answer rather than guess (S6).

## Decision

### Resolution Order

`ask` receives the question with the app it was asked in. It resolves the Live releases of the app's ontologies, limited to the app's connections and to what the person may read (architecture section 6.5). Then, in order (FR-ASK-02, D-056):

```mermaid
flowchart TD
  q[Question in an app] --> s1{1 Certified: a certified metric or rule matches?}
  s1 -->|yes| c[Answer, mark Certified; stored value if current]
  s1 -->|no| s2{2 Compiled: a selection from the release catalog?}
  s2 -->|yes| g[Compiler builds SQL; mark Generated]
  s2 -->|no| s3{3 Drafted: app allows it?}
  s3 -->|yes| d[Engine drafts; data plane checks against the release; up to three corrections; mark Generated]
  s3 -->|no| r[4 Refusal naming what is missing]
  d -->|fails| r
```

1. **Certified.** The retrieval index proposes the certified metrics and rules closest to the question (ADR 0033); a language model picks one or none and fills its parameters. A stored value that is still current is served at once (FR-MET-08, ADR 0017).
2. **Compiled.** A language model fills a selection from the release catalog; the compiler builds the SQL (ADR 0030). Nothing the model wrote reaches the statement except values, as parameters.
3. **Drafted**, where the app allows it. The engine drafts SQL from the release catalogs (ADR 0008). The data plane checks it against the ontology, every table, column and join must be an approved one, and returns its errors to the engine at most three times. A drafted query always runs through Trino's own planner (ADR 0032).
4. **Refusal.** It names the reason in business words, no data behind a concept, outside the person's scope, an ambiguous term with its candidates, and offers the next step (FR-ASK-04).

A language model writes query text in step three only (FR-ASK-02).

### Marks and Explanation

The answer carries its mark (Certified or Generated), the step that built it, references, releases and data time (architecture section 6.5 step 8, FR-ASK-03). "How this was worked out" follows one order, written by the platform (FR-ASK-12). Questions about the meaning of a word are answered from the model, without a query.

### Across Ontologies

The only join points are the concepts two ontologies share by reference or by an approved equivalence. Where they share none, `ask` answers within each ontology and returns the typed result "cannot join" (D-046, FR-APP-07).

### Demand

A refused question joins the demand list; a question answered at step two or three joins it too, under its selection (FR-VAL-04, D-092). A question stores text, app, step, selection, references, query hash and mark, never result rows (architecture section 5, group Ask).

### Agents

The gateway tool `ask` follows the same steps. A contract says whether `ask` may return Generated answers to the agent; by default it returns Certified answers only (FR-GTW-01).

## Consequences

- Proof P2 measures the steps: certified 100% correct, generated at least 80%, at least eleven of the twelve selection questions through the compiler, refusals 10 of 10.
- Every answer runs through the query pipeline with the person's rights (ADR 0010), and every question is logged (FR-ASK-08).
