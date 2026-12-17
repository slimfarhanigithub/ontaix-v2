# ADR 0030: The Compiler and the Grammar of a Selection

Status: Accepted, 2026-12-17.
Requirements: FR-RUL-01, FR-RUL-09, FR-RUL-10, FR-MET-01, FR-MET-04, FR-ASK-02, FR-ASK-12, FR-PAG-06, FR-USE-09, FR-DFL-05, NFR-PRT-05, NFR-SEC-05, S2.
Decisions: D-055, D-060, D-063, D-148.

## Context

A language model that writes SQL is often wrong on enterprise schemas, and a rule whose SQL a model wrote cannot be trusted to run the same way twice (docs/09 section 7, with its sources). Apollo's lesson on connectors: what is approved is a grammar, not a statement (D-055). The semantic layers of the market let a model pick governed elements while an engine writes the joins (docs/09 section 7).

## Decision

### A Pure Function

`packages/compiler` turns a selection into SQL. It is a pure function: no network, no database, no language model (architecture section 7a).

| Operation | Returns |
|---|---|
| `compile(selection, release_catalog, row_filter, dialect)` | SQL tree, parameters, elements used |
| `explain(selection, release_catalog)` | the method in plain words |

### The Grammar of a Selection

A selection names things of the model, never things of a database: one scope concept, properties, conditions (property, operator, value), grouping, one measure with its aggregation, a period and a time grain. Operators are a closed set: equals, differs, in, greater, greater or equal, less, less or equal, between, is empty.

### Rules of Compilation

- **Names by lookup.** Each concept, property and relationship is looked up in the release catalog; the compiler writes the table, column and join stored there. A name not in the catalog is a refusal, never a string passed through.
- **Values are parameters.** A value never becomes statement text.
- **Scope first.** The row filter is composed before anything else. A condition of the selection is joined to it with AND and cannot widen it.
- **Counts of what is left out.** For a rule the compiler also builds the count of records whose needed values are missing, "not evaluated"; for a metric, the count of records excluded (D-060).
- **One tree, several dialects.** The compiler builds a sqlglot syntax tree and writes it in the federation dialect or in the dialect of one data source (ADR 0032).
- **Plain words.** `explain` writes the method from templates, in English. No language model writes an explanation of a figure (FR-ASK-12).
- **Audit.** The log of a query holds the hash of the selection, the elements used, the release and the hash of the statement.

```mermaid
flowchart LR
  s[Selection: concepts, properties, operators, values] --> c[compile]
  cat[(Release catalog: tables, columns, joins)] --> c
  rf[Row filter] --> c
  c --> t[SQL tree with parameters]
  t --> dp[Data plane: pipeline from step 2]
```

### Stored Once, Compiled per Release

A rule or a metric stores its sentence and its structure. Its SQL is built at each release from the pinned bindings, kept in the release catalog with its hash, and tested there (ADR 0009). Two consumers of the same definition, parameters and release always get the same statement (FR-MET-04). A change of binding never needs a language model.

### Consumers

Rules, metrics, breakdowns, what-if, personal agents, step two of Ask (ADR 0031) and the page of a record (architecture section 6.5b). Version 1.1 dataflows hold no free SQL either (FR-DFL-05).

## Consequences

- The gate suite "Compiler" proves determinism, refusal of unknown names, hostile values kept as parameters, no widening of a row filter, and equal results across dialects.
- Meaning never names a table: only bindings do (NFR-PRT-05).
- A statement from the compiler reaches the data plane as a tree and is not parsed again (ADR 0010).

## Open Points

- Architecture section 7a heads a rule "Three counts" but describes two: "not evaluated" for a rule and "excluded" for a metric. The kit does not name the third.
