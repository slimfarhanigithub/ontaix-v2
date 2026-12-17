# ADR 0006: Personal Agents as Stored Recipes

Status: Accepted, 2026-12-17.
Requirements: FR-PAG-01 to FR-PAG-12, FR-AGT-18, FR-AGT-15, FR-ACC-08, S1, S2, S3.
Decisions: D-051, D-052, D-053, D-184, A-024.

## Context

Business users can create personal agents in version 1: small agents that watch a metric or send a summary, for the person who created them (D-051). Self-service must add no access and no second type of risk. What is safe by construction needs no approver (D-052).

## Decision

### A Recipe, Not a Program

A personal agent is an `agent` row of type personal, tied to one person and one app, with one `agent_recipe`: template, parameters, schedule, channel (architecture section 5, group Agents). The template is one of four (FR-PAG-02): watch a metric, watch a rule, a summary on a schedule, follow a question.

It has no permission rows of its own. It has no tool, no plan and no gateway token: it cannot do anything a recipe does not describe (architecture section 6.6a). It sends and receives no task between agents (D-184).

### Creation

A person writes a sentence or picks a template. A language model drafts the recipe; the person reviews it as a short form. The recipe is replayed on the last 30 days, so the person sees what it would have sent, then stored (FR-PAG-03). A question that was answered by a drafted query (Ask step three, ADR 0031) cannot become a recipe; the page says so and offers to ask a builder (FR-PAG-06, FR-PAG-12).

### A Run

```mermaid
sequenceDiagram
  participant W as Worker
  participant A as api: apps, identity
  participant D as Data plane
  participant N as Notifications
  W->>A: resolve what the person may read now: app, Live releases, row filter
  alt person no longer has the app
    W->>W: stop the agent
  else
    W->>D: compiled metric, rule or selection
    D-->>W: result within the person's scope
    W->>W: evaluate the condition (platform, no model)
    W->>N: message to that person only, with references
  end
```

1. On schedule the worker resolves what the person may read at that moment: the app, the Live releases, the row filter (FR-PAG-04).
2. The stored metric, rule or selection is compiled (ADR 0030) and runs through the data plane like any other query: same policy engine, same limits, same data source budget (FR-PAG-07).
3. The platform evaluates the condition. No language model takes part in a run (S2, FR-PAG-06).
4. A message goes to that person only, in the app and by email if they chose it (FR-PAG-05). The run and its cost are recorded.

### Control

No approval is needed for each personal agent. The Builder of an app allows them and chooses the templates; an organization policy can switch them off and sets the limits (FR-PAG-08). Defaults: five per person and per app, hourly at most, paused after 60 days if no message was opened (A-024). The registry lists them apart from the other agents, and a Governor can pause one, all those of an app, or all of them, within 5 seconds (FR-PAG-10). A personal agent has no review date; it stops when its person loses the app (FR-AGT-15) or is deactivated by SCIM (FR-ACC-08). When what it reads no longer exists, it pauses and tells its person why (FR-PAG-11).

## Consequences

- A personal agent gives no access the person does not already have, because every run re-resolves the person's rights.
- Its cost and load count against the data source budget like any query.
- The gate suite "Personal agents" proves that none returns a row its person may not see, including after a change of role.

## Open Points

- A personal agent is an `agent` row, and an agent is an item of a workspace (FR-AGT-01). The kit does not say whether a personal agent has an `item` record, a definition, a place in the recycle bin or a workspace (the workspace of its app). Its life is tied to a person and an app, not to a workspace.
