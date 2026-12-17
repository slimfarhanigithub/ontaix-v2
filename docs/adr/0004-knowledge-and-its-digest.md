# ADR 0004: Knowledge and Its Digest

Status: Accepted, 2026-12-17.
Requirements: FR-KNW-01 to FR-KNW-16, FR-CAP-03, FR-CAP-05 to FR-CAP-08, FR-CAP-14, FR-MOD-02, NFR-SEC-04, NFR-SEC-07, S2, S6.
Decisions: D-038, D-039, D-084, D-111, D-141, D-169, A-014, A-015.

## Context

The workshop becomes knowledge (D-038): an item of a workspace that receives transcripts, recordings and documents about the business, and prepares them for the ontologies and processes connected to it. One upload must serve several ontologies, nothing must be proposed twice, and nothing enters a model without a person. This ADR fixes the item, its storage and the path from material to proposals. ADR 0023 fixes the inside of the digest: its fixed order, the checks behind a confidence and the conformance job.

## Decision

### The Item and Its Tables

Knowledge is an item (ADR 0001) with a required `topic` (FR-KNW-01). Its tables are those of architecture section 5, group Knowledge. The rules that matter:

- Each file goes to the object store, type-checked from its bytes, size-limited and scanned (NFR-SEC-07). A job per file reads it into segments: transcription with speakers for a recording, parsing for a transcript or a document.
- A segment holds speaker, start, end and text, or page and text. Segments are never changed.
- A statement has a type (one of six), its wording, a confidence and a fingerprint; its evidence points to segments.
- A `statement_version` is the full list of statements after one applied change, with its author and reason. `knowledge.version_in_use` names the one that connected ontologies read (FR-KNW-13, FR-KNW-14). Versions are never deleted.
- `statement_use` keeps, per ontology, what became of each statement: proposed, approved, rejected, discarded, or nothing and why. It is the memory that stops a statement from being proposed twice (FR-KNW-08).

### From Material to Proposals

```mermaid
flowchart LR
  up[Upload] --> read[Read job per file: segments]
  read --> dig[Digest job: statements, version]
  dig --> conn{Approved connection to an ontology?}
  conn -->|yes, per ontology| gen[Generation job: proposals]
  gen --> q[Owner's queue in Changes]
```

1. The digest job turns segments into statements (ADR 0023).
2. For each approved connection, a generation job turns the statements of the version in use into proposals for that ontology. It reads the parts of a statement, never its sentence (FR-KNW-18). It reuses a concept that has a home (ADR 0003), places new concepts in a domain product, runs conflict and duplicate detection against the approved model and the open proposals, and records the outcome in `statement_use`.
3. What generation produces arrives as open proposals and waits for an explicit approval in Changes, even when an Owner started it (D-111).
4. New material repeats the read, the digest and the generation for the new statements only.

Concepts, relationships and properties become proposals of the model; process steps become proposals of the process. A rule or a metric heard in knowledge is not created: it stays a statement and is attached as evidence when a builder writes that rule or metric (D-084).

Direct capture, a typed or spoken sentence or an ontology file, goes through `capture` and joins the flow at the generation step for one ontology, without a knowledge item (A-015, architecture section 6.1).

### Access and Use

The full material is readable only with a role on the knowledge item's workspace; an evidence excerpt travels with the proposal it supports (FR-KNW-10). An agent or an app never reads a statement: it reads what was approved and released (D-169). Text in the material is data, never an instruction (NFR-SEC-04).

## Consequences

- One upload feeds several ontologies, each with its own proposals and its own memory.
- Changing the version in use never changes an ontology by itself: an open proposal whose statement is gone becomes superseded (FR-KNW-15).
- The knowledge tables arrive in wave 2; the upgrade step that turns v1 document imports into knowledge items arrives with them (architecture section 5).

## Open Points

- FR-CAP-08 says evidence survives the deletion of the source file. FR-KNW-16 says that when a file is deleted for retention or for the erasure of a person, its sentences are removed from every version. Architecture section 5 says segments are never changed. The kit does not say which of the two holds for evidence excerpts, nor what becomes of a statement whose only quote is removed, given that a statement without a quote is not kept (FR-KNW-20).
