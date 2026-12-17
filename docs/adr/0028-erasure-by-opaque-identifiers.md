# ADR 0028: Erasure by Opaque Identifiers

Status: Accepted, 2026-12-17.
Requirements: FR-ACC-10, FR-ACC-08, FR-AUD-01, FR-AUD-02, FR-KNW-16, NFR-PRV-03, NFR-PRV-04.
Decisions: D-115, D-127, D-120.

## Context

The right to erasure of the GDPR and a hash-chained audit log must both hold: personal data is kept out of the log and erased where it lives (D-127). Approvals, proposals and the audit chain must stay valid after a person is erased. Whether this answers every request is for the client's legal advisers (D-127).

## Decision

### One Place Holds a Person

Only `user` holds a person's name and email address; every other table refers to a person by identifier (architecture section 5, group People). Audit entries hold identifiers only, never a name, an address or a text that a person typed (ADR 0015).

### What Erasure Does

On request, an Administrator erases a person (FR-ACC-10):

| Erased | Kept |
|---|---|
| name and email address | the identifier, which no longer resolves to anyone |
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

- Architecture section 5 names one table, `user` (carried), as the only holder of a person's name and email. The carried v1 schema holds the email on `account` and the per-organization directory on `app_user`, and one account can belong to several organizations through `account_membership` (v1 ADR 0020, FR-ACC-05). The kit does not say whether an Administrator of one organization erases the membership's directory user only, or the account across all its organizations.
- FR-KNW-16 removes the sentences of a file deleted for the erasure of a person; the kit does not say which files an erasure deletes (those the person uploaded, or those in which the person speaks), and FR-CAP-08 says evidence survives the deletion of its source file (ADR 0004).
