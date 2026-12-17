# ADR 0022: The Git Integration

Status: Accepted, 2026-12-17.
Requirements: FR-WSP-22, FR-WSP-23, FR-WSP-20, FR-DAT-04, NFR-SEC-02.
Decisions: D-147, D-151, A-049.

## Context

The owner wants history, comparison and backup of the definitions in the client's own repository, and later promotion between environments (D-151). Version 1 commits from Ontaix to the repository; version 1.1 brings changes back as proposals.

## Decision

### The Link

An Administrator of a workspace links it to one repository: Git provider, repository, branch, folder, with an access token kept in the secret store. "Test connection" checks it before it is saved (FR-WSP-22). One workspace links to one branch of one repository (A-049). `git_link` holds provider, repository, branch, folder and a reference to the token; `git_sync` holds one row per sync: commit, person, items, result (architecture section 5, group Workspaces).

### What Is Committed, and When

Ontaix commits one folder per item under the linked folder, holding its definition (ADR 0019):

| Item | Committed at |
|---|---|
| Ontology | each release of a domain product |
| Dataset | each saved version |
| Process, agent, action | when they go Live |
| App | each publication |

The first sync commits what is already Live or published. Each commit carries the name of the person who approved and the release or approval it comes from. Client rows, credentials, knowledge items and data sources are never synced (FR-WSP-22).

```mermaid
sequenceDiagram
  participant API as apps/api
  participant W as Worker
  participant S as Secret store
  participant G as Client Git server
  API->>W: git_sync job (release, approval or publication)
  W->>S: read access token
  W->>W: write one folder per item
  W->>G: commit in the approver's name, push over HTTPS
  G-->>W: result recorded in git_sync
```

### Transport

Git over HTTPS with an access token, so it works with GitHub, Azure DevOps, GitLab and any Git server (A-049), through a library, never a shell command (architecture section 14). Ontaix opens the connection; the Git server never calls Ontaix in version 1, so no inbound connection is needed (FR-DAT-04). The token is mounted only in the worker, and egress to the Git server leaves from the worker through the allow-list of the organization (architecture section 11).

A sync that fails is retried by the job and shown on the page with its reason (architecture section 6.6b). The page lists every item with its Git status (Synced, Uncommitted, Excluded), its version and the date of its last sync. "Disconnect workspace" leaves the repository as it is. Connecting, disconnecting, each sync and each failure are audited.

### Version 1.1

A commit made on the linked branch by someone else arrives as proposals on the items it touches, with the Git status "Update required"; the owner of each item approves or rejects them, and nothing goes Live by itself (FR-WSP-23).

## Consequences

- The client's repository becomes a readable history of approved definitions, with no client row in it.
- The gate suite "Git integration" runs against a test repository.

## Open Points

- Architecture section 4 puts Git sync in the `definitions` module; architecture section 5 lists `git_link` and `git_sync` in the group Workspaces, which the `workspaces` module owns. The kit does not say which module owns the two tables (ADR 0037).
- Architecture section 6.6b names release, approval and publication as the events that create a sync; FR-WSP-22 adds each saved version of a dataset. This ADR follows FR-WSP-22.
