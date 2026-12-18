# ADR 0028: Erasure by Opaque Identifiers

Status: Accepted, 2026-12-17.
Requirements: FR-ACC-10, FR-ACC-08, FR-AUD-01, FR-AUD-02, FR-KNW-16, NFR-PRV-03, NFR-PRV-04.
Decisions: D-115, D-127, D-120.

## Context

The right to erasure of the GDPR and a hash-chained audit log must both hold: personal data is kept out of the log and erased where it lives (D-127). Approvals, proposals and the audit chain must stay valid after a person is erased. Whether this answers every request is for the client's legal advisers (D-127).

## Decision

### One Place Holds a Person

Two tables hold a person's name and email address, each for its own purpose, and every other table refers to a person by identifier (architecture section 5, group People): `account`, the sign-in identity of one person across the organizations they belong to (ADR 0020), and `app_user`, the directory entry of that person in one organization, with the identity of single sign-on (`issuer`, `subject`). Erasure in one organization erases its `app_user` row; the `account` is erased when it holds no other membership (FR-ACC-10). Audit entries hold identifiers only, never a name, an address or a text that a person typed (ADR 0015). Text a person typed that an audit entry needs, such as the reason of a support session, lives in an erasable table of its own that the entry names by identifier (`support_session_reason`); the API resolves it when the log is read.

### What Erasure Does

On request, an Administrator erases a person (FR-ACC-10):

| Erased | Kept |
|---|---|
| name and email address, and the single sign-on `issuer` and `subject` of their `app_user` | the identifier, which no longer resolves to anyone |
| the text of their questions and messages | their approvals and proposals, under the identifier |
| their personal agents and their notifications | the audit entries and the chain |

The account is closed. The erasure is itself an audit entry without personal data. Names in the audit log, its exports and evidence packs are resolved when they are shown or built, so an erased person appears there only as the identifier. When a file is deleted for the erasure of a person, its sentences are removed from every version of the statements (FR-KNW-16).

```mermaid
flowchart LR
  req[Administrator erases a person] --> del[Delete name, address, typed text, personal agents, notifications]
  del --> keep[Keep identifier in approvals, proposals, audit]
  keep --> aud[Audit entry: erasure, identifiers only]
  aud --> ver[Chain verifies unchanged]
```

### Provisioned People

A person provisioned by SCIM is erased once the identity provider has removed them, so that a later synchronization does not create them again (FR-ACC-10, FR-ACC-08).

## Consequences

- After an erasure, no table holds the person's name, address or typed text, and the audit chain verifies (test plan section 4, suite Provisioning and erasure).
- Every table that stores text a person typed must be known to the erasure, so that it is deleted; the data map lists them (NFR-PRV-03).
- The event catalogue carries an erasure event (architecture section 15).

## Open Points

- FR-KNW-16 removes the sentences of a file deleted for the erasure of a person; the kit does not say which files an erasure deletes (those the person uploaded, or those in which the person speaks), and FR-CAP-08 says evidence survives the deletion of its source file (ADR 0004).
