# ADR 0024: Tasks Between Agents and the Effective Access

Status: Proposed, 2026-12-17. Waits for trial T-004, which decides the shape of `contracts/a2a.yaml` and the wire formats accepted, by passing a task over A2A in both directions with an agent built in Microsoft Copilot Studio.
Requirements: FR-AGT-18, FR-AGT-16, FR-AGT-02, FR-AGT-04, FR-AGT-08, FR-GTW-10, FR-GTW-11, FR-WSP-05, NFR-SEC-04, S3.
Decisions: D-176, D-177, D-178, D-179, D-180, D-182, D-183, D-184, D-185, D-187, A-051.

## Context

Direct agent-to-agent work is in version 1, in both directions, over the A2A standard (D-176, D-187). The known weakness of agent-to-agent is that an agent with few rights gets more by asking an agent with many (D-179). Loops and injected instructions are the two other known risks (D-184).

## Decision

### Named, With a Mode

An agent sends a task to another agent only when its contract names that agent, with one of the three modes of an action: Automatic, Requires approval, Not allowed (D-177). By default no agent is allowed. `contract_agent` holds, per contract, each agent it may send a task to, with its mode; it is a permission row like the others. The pair is a connection between two items that the Owner of the receiving agent approves (FR-WSP-05). A receiver accepts tasks only with the trigger Agent task (D-178).

### The Flow

```mermaid
sequenceDiagram
  participant S as Sender agent
  participant G as Gateway
  participant P as Approver
  participant R as Receiver
  S->>G: send_task(receiver, text)
  G->>G: contract_agent of sender, chain, depth, tasks per day
  alt Requires approval
    G->>P: approval shows receiver and text
    P->>G: approve
  end
  alt receiver built in Ontaix
    G->>R: agent_task and one agent_run, token carries both contracts
  else receiver built elsewhere
    G->>R: A2A SendMessage, signed in as its card asks
  end
  R-->>G: result
  G-->>S: result as untrusted content
```

1. The gateway checks `contract_agent` of the sender: Not allowed, or an agent that is not named, is refused with the reason; Requires approval creates an approval that shows the receiver and the text (architecture section 6.6c).
2. It checks the chain: the receiver is not already in it and the depth is at most 3. It checks the tasks per day of the sender.
3. Receiver built in Ontaix: the gateway creates an `agent_task` and one `agent_run`, whose token carries both contracts. `agent_task` links the task to the run, with the sender, the receiver, the chain and its state.
4. Receiver built elsewhere: the gateway signs in with `agent_outbound_auth` and sends the task to the A2A address of its stored card (ADR 0025). Ontaix signs in as the card asks: OAuth 2.0 client credentials, OAuth 2.0 authorization code with a stored refresh token, or an API key in a header; the secret lives in the secret store (FR-GTW-11, D-183).
5. A task from an agent built elsewhere enters at the A2A address of the receiver with the token of the sender, and goes through steps 1 to 3.
6. The result returns to the sender as content: it is passed to its model as untrusted text and cannot change a contract (NFR-SEC-04). The trace of each run names the other agent (FR-AGT-08).

### The Effective Access

A run started by a task uses only what both contracts allow (D-179). The gateway checks it at each tool call:

| Part | Effective value |
|---|---|
| Data access | the common part of the two contracts' concepts and properties |
| Row filter | both row filters apply |
| An action | the stricter of the two modes |

The model of the receiver never reads what the sender may not. The contract of the sender shows the result as Effective access, with what is left out as Not included.

### Class and Limits

A task to an agent built in Ontaix never changes the class of the sender, because the effective access applies to every action. A task to an agent built elsewhere counts like an action: Requires approval gives Supervised; Automatic gives Autonomous and needs a Governor; the default mode is Requires approval (D-180). Limits: tasks per day on the contract of the sender; run limit and budget on the receiver. A personal agent sends and receives no task (D-184).

### A2A Door

The gateway is the only A2A door, in both directions. Version 1 serves A2A 1.0 over the JSON-RPC binding, with SendMessage, GetTask and CancelTask, and accepts the earlier wire format: a version header empty or 0.3, the earlier method names, the card at its earlier well-known path. A task that lasts is read again with GetTask; no streaming, no push notification (D-182; https://a2a-protocol.org/latest/specification/, read 17 December 2026, as cited in docs/09 section 9).

## Consequences

- No agent gains rights through another agent; the gate suite "Tasks between agents" proves each refusal and the intersection.
- The token of a run started by a task carries both contracts, so the effective access is computed at the gateway, not stored.

## Open Points

- Architecture section 5 says an `approval` belongs to one requested action; this flow needs an approval for a task (ADR 0013).
- Architecture section 5 (group Workspaces) does not list agent-to-agent among the allowed directions of a connection (ADR 0001).
- Architecture section 9 lists `send_task` and `start_agent` among the gateway tools; FR-GTW-01 does not. `contracts/mcp-tools.yaml` should follow the architecture and FR-GTW-01 should be completed.
- How a native agent's run obtains a token that carries two contracts is not described (ADR 0012).
