# ADR 0012: Agent Identity

Status: Proposed, 2026-12-17. Waits for trial T-004, which verifies that two agents built elsewhere receive their tokens under the two grants (client credentials, and authorization code with PKCE) and connect to an early gateway, one of them built in Microsoft Copilot Studio.
Requirements: FR-GTW-02, FR-GTW-03, FR-GTW-04, FR-AGT-11, FR-AGT-12, FR-GTW-08, FR-GTW-10, NFR-SEC-03, S3.
Decisions: D-064, D-116, D-117, D-144, D-174, D-175, D-182, D-185.

## Context

Agents and applications built elsewhere, and the agents built in Ontaix, reach Ontaix through one door, the gateway (D-144). Each must have a registered identity; a caller without one is refused and listed (FR-AGT-12). The 2026-07-28 revision of the Model Context Protocol requires every MCP server to implement Protected Resource Metadata (RFC 9728) and to accept only tokens issued for it (D-116; https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization, as cited in docs/07 D-116). v1 let an agent present a bearer token whose issuer and subject matched an `agent` row (v1 ADR 0003); V2 replaces that with an authorization server of its own.

## Decision

### Authorization Server and Resource Server

Each registered agent, and each registered application (FR-GTW-08), is a pre-registered client of the authorization server of Ontaix. The server issues short-lived signed tokens, valid 15 minutes, that carry organization, agent and contract version. Signing keys rotate (architecture section 9).

The gateway is an OAuth 2.1 resource server. It publishes its Protected Resource Metadata (RFC 9728) and accepts only tokens whose audience is the gateway (RFC 8707). A token issued for another audience is refused.

### Two Grants

An agent built elsewhere receives its token under one of two grants, chosen when it is created (D-174):

| Grant | For | Registered with it |
|---|---|---|
| Client credentials | a service that keeps a secret | the client and its secret |
| Authorization code with PKCE | a platform that signs in once through a browser | a redirect address; refresh tokens are issued |

There is no dynamic client registration and no API key in version 1. Connection details show the grant, the token address and, for the second grant, the authorization address and the redirect address. The gateway address must be reachable from the platform of the agent.

```mermaid
sequenceDiagram
  participant Ag as Agent built elsewhere
  participant AS as Authorization server of Ontaix
  participant G as Gateway
  Ag->>G: GET Protected Resource Metadata
  G-->>Ag: authorization server, resource
  Ag->>AS: token request, client credentials or code with PKCE
  AS-->>Ag: token, 15 minutes, audience gateway, org, agent, contract version
  Ag->>G: tool call with token
  G->>G: check signature, audience, agent enabled, contract
```

### Native Agents

Native agents run on a typed agent library that calls the gateway over MCP like any outside agent (ADR 0034). There is no private path.

### Every Call

Every call is checked against the contract named in the token, the row filter, the rate and the budget, then logged and metered into `agent_usage` (FR-GTW-03, FR-GTW-04). Pause takes effect at the next call, within 5 seconds (FR-AGT-09). The same tokens serve the A2A door (ADR 0024, FR-GTW-10).

### The Token of a Native Agent

A native agent holds no secret. For each run, the worker asks the authorization server for a run token, authenticating with its own workload identity and naming the run. The authorization server issues the token only for a run that exists and is running: audience the gateway, 15 minutes, carrying organization, agent, contract version and run. For a run started by a task, the token carries both contracts, and the gateway applies their common part (ADR 0024). While the run lasts, the worker asks again before the token ends; a finished, paused or cancelled run gets no token. Agents built elsewhere keep their two grants (D-174).

## Consequences

- An agent's rights are its contract, checked at every call; the token names the contract version it was issued under.
- The threat model of the gateway (NFR-SEC-03) answers each risk of the OWASP Top 10 for Agentic Applications (2026 edition) with a control and a test (D-117); the identity controls of this ADR are among them.
- T-004 settles whether Copilot Studio's preview accepts this sign-in (D-185).

## Open Points

- Architecture section 9 says signing keys rotate but gives no period; the contracts should not fix one until it is recorded in `docs/07`.
