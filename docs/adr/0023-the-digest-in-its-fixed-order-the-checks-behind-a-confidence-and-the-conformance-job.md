# ADR 0023: The Digest in Its Fixed Order, the Checks Behind a Confidence and the Conformance Job

Status: Accepted, 2026-12-17.
Requirements: FR-KNW-03, FR-KNW-04, FR-KNW-17 to FR-KNW-24, FR-MOD-27, FR-VAL-08, NFR-SEC-04, S2, S6.
Decisions: D-160, D-163, D-165, D-166, D-167, D-168, D-170, D-173.

## Context

A language model reads the material, and a reader makes errors. The owner asked for a breakdown "extremely precise", for side talk to be filtered, and for what people said to be checked against the data (D-160, D-165, D-173). The reader cannot be made perfect; its errors must be made unable to pass (D-166).

## Decision

### The Digest Reads in a Fixed Order

The digest job of ADR 0004 reads the segments of a file in this order (architecture section 6.1 step 2):

```mermaid
flowchart LR
  rel[1 Relevance: each sentence against the topic] --> ext[2 Extraction: statements from on-topic sentences]
  ext --> sec[3 Second reading: independent pass]
  sec --> chk[4 Checks by the platform]
  chk --> conf[5 Confidence computed]
  conf --> q[6 Missing parts become questions]
  q --> m[7 Merge and mark conflicts inside the item]
```

1. **Relevance.** Each sentence is read against the topic of the item, with the sentences around it, and gets one result: Used, No fact (on topic, no statement) or Off topic. An off-topic segment is never evidence (FR-KNW-23, D-173).
2. **Extraction.** Statements are made from on-topic sentences only, each with one fact, the parts of its type, and the origin of each part: Said, Inferred or Not said (FR-KNW-18, D-165). A sentence on topic that no statement uses has no fact.
3. **Second reading.** An independent pass over the same sentences; a statement both passes find agrees.
4. **Checks.** The platform, not a model, runs the checks (FR-KNW-20, D-167).
5. **Confidence.** The platform computes it from the checks and drops a statement with no quote.
6. **Questions.** A required part that was not said, or a vague word, stays empty and becomes a `knowledge_question` that names the part (FR-KNW-19, D-166).
7. **Merge.** Statements that say the same thing are merged with all their evidence; statements that contradict each other inside the item are marked "in conflict" (FR-KNW-04, D-170).

Each part type has its fixed list (D-165). Every sentence of a file is accounted for, and the counts add up (FR-KNW-17).

### The Checks Behind a Confidence

`statement_check` holds the checks of each statement, each Passed or Failed:

| Check | Passes when |
|---|---|
| Quote | the quote is found word for word in the material |
| Names and numbers | every name and number of the statement is in its quotes |
| Second reading | the independent reading gives the same statement |
| Parts | the required parts are complete |
| Heard clearly | for a recording the platform transcribed only (FR-KNW-22, D-168) |

High: the four pass. Medium: one does not pass. Low: two do not pass, or the second reading did not find the statement. No quote, no statement. Bar: a statement marked High is right 97 times in 100 on the reference material (FR-KNW-20).

### The Conformance Job

When a release of a connected ontology goes Live, once a day, and on demand with Run check, a job asks the data plane, for each statement the data can speak to, one aggregate query, and writes a `statement_verdict`: Confirmed, Contradicted with its number of records, or No data (FR-KNW-24, architecture section 6.1 step 7). Confirmed means, by type: concept, a table holds it; property, a column; relationship, a join; process step, the order is followed; rule and metric, the measure can be computed (D-163).

What the data shows and no statement explains becomes a `gap` of type question, with its figure: a state value nobody named, a transition that is not designed, a table much used outside the model, one metric computed in two ways (D-160). Gap types: contradicted statement, statements in conflict, question from the data, open question (architecture section 5, group Conformance). An owner resolves each gap; a resolution changes the model only through a proposal, and `gap_resolution` is never deleted (FR-MOD-27). The figure of a gap is an aggregate; no client row is stored.

## Consequences

- The evaluation thresholds of test plan section 5 (precision 0.85, recall 0.80, High right 97 in 100, off-topic limits) measure the digest; the gate suite "Conformance" checks verdicts and gaps against the truth file.
- A model call is a step of its own in the job (ADR 0035), so a resumed digest never repeats a reading.
- The conformance report (FR-VAL-08) reads the verdicts and gaps; it computes nothing of its own.

## Open Points

- The bands are defined over four checks. When "Heard clearly" is added for a recording, the kit does not say whether the bands count over five checks or whether "Heard clearly" counts like the other four.
