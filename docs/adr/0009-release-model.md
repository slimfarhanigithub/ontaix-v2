# ADR 0009: Release Model

Status: Accepted, 2026-12-17.
Requirements: FR-REL-01 to FR-REL-10, FR-MOD-10, FR-MOD-17, FR-MOD-22, FR-APP-08, FR-AGT-03, FR-AGT-07, S4, S5.
Decisions: D-012, D-045, D-081, D-149.

## Context

The release is the control point (D-012). People, apps and agents must read one tested state of the model, and a failed check must not be overridable. There are no development, test and production workspaces: releases carry these stages (D-045).

## Decision

### Three Stages per Domain Product

Each domain product has three stages of content: Draft (working), Test (candidate), Live (served) (FR-REL-01). Every approved change increments the draft version of its domain product (FR-MOD-10).

### Tables

`release`, `release_item`, `release_check`, `release_approval`, `release_dependency`, `live_pointer`, `release_catalog_*` (architecture section 5, group Releases):

- A release is immutable.
- `live_pointer` holds one release per domain product.
- The catalog tables are the run-time read model, keyed by release. Ask, apps, agents, the gateway and the compiler read them by release identifier, never the draft (S5).
- `release_dependency` records the home release each reused concept was tested with (ADR 0003).

### Flow

```mermaid
stateDiagram-v2
  [*] --> Draft
  Draft --> Test: Send to Test, immutable snapshot, catalog filled
  Test --> Draft: Back to draft, withdrawn
  Test --> Live: checks pass, approvals given, pointer moved in one transaction
  Live --> AtRisk: scheduled re-check fails
  Live --> Previous: a newer release goes Live
  Previous --> Live: Rollback, one action
```

1. "Send to Test" writes an immutable snapshot (concepts, relationships, properties, bindings, rules, metrics, processes and the agent contracts that depend on the domain product) and fills the release catalog tables (FR-REL-02). The engine's snapshot is stored with it (ADR 0008). The compiler rebuilds the SQL of every rule and metric from the pinned bindings and stores it with its hash (ADR 0030).
2. The worker runs every check against the candidate catalog and records each result: bindings within thresholds, no breaking drift, rule tests, metric tests, answer tests, agent replays, no open conflict on an element of the candidate, every reused concept Live in its home (FR-REL-03). A deprecated element still read by a Live app or agent cannot be removed before its date (ADR 0026).
3. Approvals are collected: the Owner, and a Governor when the release holds a sensitive change (FR-REL-05). A failed check blocks Live; nobody can override it.
4. "Go Live" moves the live pointer in one transaction and emits an event (FR-REL-06). The next read uses the new release; apps need no republishing (FR-APP-08).
5. Rollback moves the pointer back, by an Owner or a Governor, audited (FR-REL-07).
6. Scheduled re-checks can mark a Live release "at risk" (FR-REL-09). When a release goes Live, a job re-checks every release that reuses its concepts (architecture section 6.4).

A conflict blocks only what it touches: the contested element stays out, and the release notes name the conflicts left open (D-081, FR-REL-08). The impact of a candidate lists everything that depends on what it changes, with audiences (FR-REL-04).

## Consequences

- Run time reads by release identifier, so a release and its catalog are a stable unit for tests, audits and evidence packs.
- A change of binding never needs a language model: the SQL is recompiled at the next release.
- The release, its approvals and its pointer move are stored before they are acknowledged (S4, ADR 0011).

## Open Points

- Process, agent and action go from Draft to Live through Submit for approval (D-149, FR-AGT-03, FR-ACT-08), while FR-REL-02 puts processes and agent contracts in the snapshot of a domain product's release. The kit does not say how the Live status of a process, an agent contract or an action relates to the Live release of the domain products it reads.
