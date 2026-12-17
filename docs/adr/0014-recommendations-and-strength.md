# ADR 0014: Recommendations and Strength

Status: Accepted, 2026-12-17.
Requirements: FR-REC-01 to FR-REC-10, FR-GTW-01, FR-VAL-01, S1, S2.
Decisions: D-017, D-107.

## Context

Agents find patterns in a process and propose improvements. An agent could overstate its evidence or try to widen its own rights. The owner wants the human to accept or dismiss every recommendation, and a solid solution, not a light one (D-017).

## Decision

### What a Recommendation Is

A recommendation has a statement, a target (process step, concept, rule or metric), a proposed change and evidence. It is made by the process analyst's detectors, which run as jobs on the Live catalog and the process statistics, or by any registered agent through the gateway tool `propose_recommendation` (FR-REC-01, architecture section 6.7). Tables: `recommendation`, `recommendation_evidence`, `recommendation_measure`.

### The Platform Assigns the Strength

The platform recomputes the evidence itself and assigns the strength, one of three: "Reasoned from the model", "Supported by the data", "Confirmed by replay" (FR-REC-02). An agent cannot set the strength. Replay computes, on a past period, how many cases the proposed change would have reached and what it would have cost, when the data allows (FR-REC-04). Every figure is computed through the data plane like any other query (S1); a language model only words the statement, which must match the computed figures (test plan section 5).

```mermaid
flowchart LR
  d[Detector job or agent] --> r[Recommendation with evidence]
  r --> p[Platform recomputes evidence]
  p --> s[Strength assigned]
  s --> o{Owner}
  o -->|accept| v[Draft ordinary proposals; fix measure and periods]
  o -->|dismiss with reason| m[Kept; fingerprint remembered]
  v --> rel[Normal approval and release]
  rel --> meas[Job measures after release]
```

### Decision by a Person

The Owner accepts or dismisses every recommendation, whatever its strength; a dismissal needs a reason (FR-REC-05). Accepting changes nothing in the model: it drafts ordinary proposals that follow the normal approval and release path (FR-REC-06). An agent cannot make a recommendation that increases its own permissions (FR-REC-10).

### Memory and Ranking

A fingerprint column supports duplicates and the memory of refusals (architecture section 5). A dismissed recommendation is not made again unless its strength rises or its measured effect changes by more than the organization's threshold (FR-REC-07). Open recommendations are ranked by expected reach, duplicates are merged, and an organization limit caps open recommendations per domain product (FR-REC-09).

### Measure

When a recommendation is accepted, its measure, baseline period and follow-up period are fixed. The measure is a certified metric or the count of a Live rule; where none fits, the recommendation says that its effect cannot be measured yet (FR-REC-08, D-107). After release a job measures, and the result may enter the value ledger (FR-VAL-01).

## Consequences

- Proof P6 expects both planted patterns with the correct strength, no noise over ten scans, no repeat of a dismissed recommendation, and the refusal of an agent's attempt to set a strength or widen its own contract.
- The strength is reproducible: it comes from stored evidence and the platform's computation, never from the text of an agent.
