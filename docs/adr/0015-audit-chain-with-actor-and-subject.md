# ADR 0015: Audit Chain, With Actor and Subject

Status: Accepted, 2026-12-17.
Requirements: FR-AUD-01 to FR-AUD-04, FR-ACC-10, FR-APP-06, FR-ACC-07, FR-VAL-07, NFR-PRV-04.
Decisions: D-003, D-021, D-115, D-127.

## Context

The audit log of v1 is append-only by trigger. V2 needs evidence that cannot be disputed (D-021), an investigation must know both who acted and whose access was used (D-115), and erasing a person must never break the log (D-127).

## Decision

### Chained per Organization

`audit_entry` gains `prev_hash`, `hash` and `subject_id`; `audit_chain_head` holds the last hash of each organization (architecture section 5, group Audit). The table stays append-only by trigger (carried). Each entry stores the hash of the previous entry of its organization and its own SHA-256 over a canonical form (architecture section 11).

```mermaid
flowchart LR
  e1[Entry n-1: hash h1] --> e2[Entry n: prev_hash h1, hash h2]
  e2 --> e3[Entry n+1: prev_hash h2, hash h3]
  e3 --> head[audit_chain_head: h3]
```

A job verifies the chain daily; an API verifies it on demand (FR-AUD-02). The result appears in evidence packs with their integrity proof (FR-VAL-07).

### Actor and Subject

Every entry names its actor and, where someone else's rights applied, its subject: an agent acting for a person, a Builder previewing as a member (ADR 0005), an operator in a support session (FR-ACC-07). Entries hold identifiers only, never a name, an address or a text that a person typed (FR-AUD-01).

### Names Resolved at Display

Names in the audit log, its exports and evidence packs are resolved when they are shown or built. After an erasure, a person appears there only as an identifier that no longer resolves (FR-ACC-10, ADR 0028). The chain stays valid because no entry held the erased data.

### What Is Recorded

Every approval, rejection, connection, publication of an app, release, rollback, policy and setting change, sign-in, role change, agent call that was refused, and the request, approval and execution of an action (FR-AUD-01, FR-ACT-11). Operator actions keep their platform-level audit (FR-AUD-04, carried).

## Consequences

- Any edit of a stored entry is detected (test plan section 4, suite Audit chain).
- Text that a person typed (a reason, a question) lives in its own table, where erasure can delete it, never in the audit entry.
- The log can be filtered, searched and exported; retention is an organization setting with a floor of one year (FR-AUD-03).

## Open Points

- Retention of the audit log has a floor of one year (FR-AUD-03), and purges run on schedule (NFR-PRV-04). The kit does not say how the chain is verified once the oldest entries of an organization are purged (for example, a stored anchor hash).
- Architecture section 11 names "a canonical form" for the hash and does not define it. The schema contract must fix it before the first entry is chained.
