# ADR 0030: The Compiler and the Grammar of a Selection

Status: Accepted, 2026-12-17.
Requirements: FR-RUL-01, FR-RUL-09, FR-RUL-10, FR-MET-01, FR-MET-04, FR-ASK-02, FR-ASK-12, FR-PAG-06, FR-USE-09, FR-DFL-05, NFR-PRT-05, NFR-SEC-05, S2.
Decisions: D-055, D-060, D-063, D-148, L-019.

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

A selection names things of the model, never things of a database: one scope concept, properties, conditions, grouping, one measure, a period and a time grain (FR-RUL-01, FR-MET-01, L-019). Operators are a closed set: equals, differs, in, greater, greater or equal, less, less or equal, between, is empty.

A **condition** has a left side, an operator and a right side. The left side is a property of the scope concept, or of a concept reached by a path of relationships. The right side is one of:

| Right side | Example |
|---|---|
| A value | Amount greater than 10,000 |
| Another property | Delivered quantity less than Ordered quantity |
| Another property scaled by a percentage | Invoiced amount greater than Ordered amount plus 5% |
| A date property shifted by days or working days | Delivery date greater than Promised date plus 2 working days |
| The time the record has spent in its current state | Time in state Waiting for approval greater than 3 days |

A condition can also ask that a related record **exists**, or does not, through a relationship, with conditions of its own on that record (a supplier with no certificate valid today). A working day is Monday to Friday; version 1 has no holiday calendar.

A **measure** is one of: a count of records; the sum or the average of a property; the difference in days between two date properties (aggregated as a sum or an average); the share of records that meet a condition; the ratio of two such measures.

```mermaid
flowchart TB
  sel[Selection] --> scope[Scope concept]
  sel --> cond[Conditions]
  sel --> meas[Measure]
  cond --> rhs[Right side: value, property, property and percentage, date and days, time in state]
  cond --> ex[Exists or not exists through a relationship]
  meas --> agg[Count, sum, average, difference in days, share, ratio of two measures]
```

### Rules of Compilation

- **Names by lookup.** Each concept, property and relationship is looked up in the release catalog; the compiler writes the table, column and join stored there. A name not in the catalog is a refusal, never a string passed through.
- **Paths by lookup.** Each step of a path is a relationship of the release catalog with an approved join binding; a step without one is a refusal. A property on either side of a comparison is looked up the same way.
- **Values are parameters.** A value, a percentage and a number of days never become statement text. Working days are counted by an expression the compiler writes for each dialect from the two dates, Monday to Friday.
- **Time in a state.** It is read from the timestamp a state binding names, or from the state log (ADR 0020). Where neither exists for the concept, the condition is a refusal that says the time cannot be measured (S6).
- **Scope first.** The row filter is composed before anything else. A condition of the selection is joined to it with AND and cannot widen it.
- **Counts of what is left out.** For a rule the compiler also builds the count of records whose needed values are missing — a property on either side of a comparison, the date that is shifted, the time in a state — reported as "not evaluated" by missing property; for a metric, the count of records excluded (D-060). A share or a ratio whose denominator is zero is the typed result "cannot be measured", never zero (S6). Architecture section 7a names this rule "Counts of what is left out": there are two counts, one for a rule and one for a metric.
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

- The gate suite "Compiler" proves determinism, refusal of unknown names and of paths without a join binding, hostile values, percentages and day counts kept as parameters, no widening of a row filter, the count of working days, the typed result of a zero denominator, and equal results across dialects.
- The reference rules and metrics that "property, operator, value" could not express, Late delivery among them, are expressed (L-019).
- Meaning never names a table: only bindings do (NFR-PRT-05).
- A statement from the compiler reaches the data plane as a tree and is not parsed again (ADR 0010).
