# ADR 0007: Data Plane and Trino

Status: Proposed, 2026-12-17. Waits for trial T-002, which decides whether federation through Trino is used in version 1, or single-source queries only through direct connectors, and the route by default for each connector.
Requirements: FR-DAT-01 to FR-DAT-05, FR-DAT-18, FR-DST-03, NFR-SEC-01, NFR-SEC-02, NFR-SEC-05, NFR-PRV-01, NFR-PRF-05, S3, S6.
Decisions: D-005, D-014, D-033, D-057, D-086, D-146, A-004, A-045.

## Context

The product connects read-only to client production databases (D-006). There must be one door to client data (S3), enforced by the network, and the client's database must be protected from the load Ontaix puts on it. A data source type should be a configuration, not a code path (D-146).

## Decision

### One Component Reaches Client Data

`apps/dataplane` is the only component that reaches client data sources. It validates, scopes, plans, limits, executes and logs every query, and reads metadata and profiles (architecture section 3). It has an internal API only and embeds `packages/policy` (ADR 0010), `packages/compiler` (ADR 0030) and `packages/connectors`.

Kubernetes network policy lets only the data plane zone reach client addresses, through a fixed outbound address or a private link. The API, the gateway and the worker cannot (architecture section 8). Data source credentials are mounted only in the data plane zone; the database holds only a reference to the secret (`data_source_secret_ref`).

### Federation

Trino presents every data source as a catalog and is the one connection path to the data sources. A data source type is one of its catalogs, set by configuration (FR-DAT-02). Types in version 1: PostgreSQL, Microsoft SQL Server and Azure SQL, MySQL, files (CSV, Parquet); the SQL analytics endpoint of Microsoft Fabric through the SQL Server connector, confirmed by T-002 (A-045).

Our own policy engine, not Trino, applies permissions and row filters, so that one rule set covers every route. Trino's access control only keeps each organization on its own catalogs (architecture section 8; docs/09 section 9, row "Access control in Trino", read 2026-11-25). One shared federation cluster serves all organizations, with catalogs and access rules per organization; a dedicated cluster for an organization that requires it (D-033). The engine of each organization reads data sources only through Trino (ADR 0008).

```mermaid
flowchart LR
  api[apps/api] --> dp
  gw[apps/gateway] --> dp
  wk[apps/worker] --> dp
  subgraph zone [Data plane zone]
    dp[apps/dataplane: policy, compiler, pipeline] --> trino[Trino: one catalog per data source]
    eng[Engine per organization] --> trino
  end
  trino -->|read-only, TLS, fixed address or private link| src[(Client databases)]
```

Query routing (pass-through of a single-source statement, the plan check of a cross-source query) is ADR 0032.

### Protection of the Client

Each data source has one `data_source_limits` row: statement timeout, row limit, concurrent queries, time windows, daily budget, an optional read replica address, and Pause (FR-DAT-05). Limits are enforced before submission and at the data source session where the driver allows. Pause refuses new queries and cancels running ones. A stored result that is still current is served without a query (ADR 0017).

A data source is read-only by contract and by test. "Test connection" reports any write privilege of the account as a warning (FR-DAT-03). A live dataset stores no row (FR-DST-03).

### Fallback

If federation fails T-002: direct connectors from `packages/connectors`, single-source queries only, and cross-source questions refused with their reason (S6, D-005). In version 1 a concept takes its data from one data source in any case (D-086).

## Consequences

- One rule set for scopes, whatever the route.
- A new data source type is a Trino catalog and a connector configuration, not a module.
- If T-002 keeps federation, Trino ships as a sub-chart of the Helm chart (architecture section 13). If it fails, cross-source relationships between concepts are answered "cannot join" in version 1.

## Open Points

- FR-DAT-02 lists files (CSV, Parquet) as a data source type of version 1. The kit does not say where those files live, or how a file data source agrees with "no client row is stored by default" (NFR-PRV-01) if Ontaix holds the file.
