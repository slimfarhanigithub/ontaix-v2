# ADR 0026: Deprecation

Status: Accepted, 2026-12-17.
Requirements: FR-MOD-22, FR-REL-03, FR-REL-04, NFR-PRT-03, FR-PAG-11.
Decisions: D-121, D-128.

## Context

Apps, agents and outside clients depend on certified definitions. Removing one on a release day breaks them. dbt gives the consumers of a model an announced date before it goes (D-121; https://docs.getdbt.com/reference/resource-properties/deprecation_date, as cited in docs/07 D-121).

## Decision

### A Date and a Replacement

An Owner deprecates a concept, a property, a metric or a rule with a date and, where one exists, its replacement (FR-MOD-22). A `deprecation` row holds element, date and replacement (architecture section 5, group Ontologies). Until the date the element keeps working with the status Deprecated.

### Everyone Who Uses It Is Told

- the Builders of the apps that show it;
- the Owners of the agents that read it;
- the people whose personal agents watch it;
- gateway clients, by a notice in every response that uses it. The notice is of the same type as the notice of a deprecated interface version (architecture section 9; ADR 0027).

Each user is told once (test plan section 4, suite Deprecation). A worker job sends the deprecation notices (architecture section 3, `apps/worker`).

### The Release Check

The release check refuses to remove the element before its date while a Live app or agent reads it. After the date it leaves the next release (FR-MOD-22, ADR 0009).

```mermaid
flowchart LR
  dep[Deprecated with date and replacement] --> warn[Users told; gateway responses carry a notice]
  warn --> rel{Release removes it?}
  rel -->|before the date, a Live app or agent reads it| refuse[Release check fails]
  rel -->|after the date| out[Leaves the next release]
```

## Consequences

- The impact of a candidate release (FR-REL-04) lists the deprecated elements it removes and their users.
- A personal agent whose element is removed pauses and tells its person why (FR-PAG-11).
- Overview lists deprecated elements still in use as an open risk (FR-GOV-01).

## Open Points

- FR-MOD-22 says that after the date the element "leaves the next release". Every change to the model is a proposal that a person approves (FR-MOD-02). The kit does not say whether the removal after the date is a proposal that an Owner approves, or happens by itself when the next release is sent to Test.
- FR-MOD-22 lists concepts, properties, metrics and rules. The kit does not say whether relationships, states and transitions can be deprecated.
