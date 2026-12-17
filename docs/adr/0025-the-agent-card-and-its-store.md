# ADR 0025: The Agent Card and Its Store

Status: Proposed, 2026-12-17. Waits for trial T-004, which settles whether Microsoft Copilot Studio reads our public card without a token (A-053), which wire format it sends, and the two shapes of the card in `contracts/a2a.yaml`.
Requirements: FR-AGT-19, FR-AGT-11, FR-GTW-10, FR-GTW-11, FR-GTW-02, NFR-SEC-04.
Decisions: D-176, D-181, D-182, D-183, D-185, A-053.

## Context

An agent built elsewhere describes itself by an A2A agent card at a well-known path: name, purpose, version, address, authentication and skills (docs/09 section 9, row "Agent-to-agent protocol", read 17 December 2026). One address is easier than a form (D-181). A card can change after it was approved, and must not change what Ontaix trusts silently. What a card says is written by someone else and is data, never an instruction.

## Decision

### Cards We Read: Agents Built Elsewhere

New agent, built elsewhere, has one optional field, Agent card address, and the action Read card. The card fills Name and Purpose and shows Version, Protocol, Authentication, A2A address and Skills; Platform, Owner and Location are typed (FR-AGT-19).

- The card is stored as approved: `agent_card` holds it with its hash and the time it was read (architecture section 5, group Agents).
- `agent_outbound_auth` holds the scheme the card asks for and a reference to the secret in the secret store, never the secret. Connection details show "Credentials: Not set" until someone sets them, and no task leaves before (FR-GTW-11).
- Read again compares. When the address, the skills or the authentication differ from the stored card, tasks to that agent stop and its Owner is told, until the Owner accepts the new card (D-181, architecture section 6.6c).
- With no card, the agent can call Ontaix and send tasks, and cannot receive one.
- What a card says is shown to people and never followed as an instruction (NFR-SEC-04).

```mermaid
flowchart LR
  read[Read card again] --> cmp{Address, skills or authentication differ?}
  cmp -->|no| go[Tasks continue]
  cmp -->|yes| hold[Tasks held; Owner told]
  hold --> acc[Owner accepts new card: stored with hash and time]
  acc --> go
```

### Cards We Serve: Agents of Ontaix

Each agent with the trigger Agent task has its own address under the gateway and its card, generated from its contract (architecture section 9):

| Read | The card gives |
|---|---|
| Without a token | name, purpose, version, address, authentication |
| With a token | the skills as well |

No list of agents is served without a token. The card is also served at its earlier well-known path for the earlier wire format (D-182). Signed cards are Later.

## Consequences

- A changed card cannot redirect tasks or change how Ontaix signs in without a person.
- The secret used to sign in to an outside agent never appears in a response, a log or the database (test plan section 4, suite Agent card and A2A).
- If T-004 shows that a platform cannot read our public card, a person types the name and the description on that platform (A-053).
