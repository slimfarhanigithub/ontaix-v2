# ADR 0020: States, the State Log and Triggers

Status: Accepted, 2026-12-17.
Requirements: FR-MOD-23 to FR-MOD-26, FR-AGT-16, FR-RUL-06, FR-PRO-03, FR-ACT-07, FR-DAT-05, NFR-PRV-01.
Decisions: D-142, D-149, D-178, D-190, D-191, A-046, A-047.

## Context

Without a state, a process cannot be measured and an agent has nothing to react to (D-142). Most client systems keep only the current status of a record, not its history. Client rows must not be stored.

## Decision

### States and Transitions Are Model Elements

`state_list`, `state`, `state_binding`, `transition` (architecture section 5, group States) are versioned and released like concepts. A concept has one state list in version 1; a record has one state at a time (FR-MOD-23). The Draft, Proposed or Live position of an element is its status, so that "state" has one meaning (D-142).

`state_binding` maps column values to states, or names the timestamp that proves each state (FR-MOD-24). A value mapped to no state is counted and shown, never hidden. A `transition` has an optional name (it is then a step), an optional role, which is a concept, and an optional trigger, a state of a related concept (FR-MOD-25, D-190, D-191). In version 1 a trigger between steps describes the business; Ontaix does not run a process.

### The State Log

Where the data source keeps a timestamp per state or a history table, the path of a record is read there. Where it keeps only the current status, `state_log` records each change Ontaix sees: per organization, the hashed record key, the concept, the old state, the new state and the time seen, nothing else of the record (FR-MOD-26). The log starts when the state list goes Live and says so (A-047).

### The State Check and Triggers

```mermaid
flowchart LR
  s[Schedule, every 15 minutes by default] --> j[State check job]
  j --> q[One aggregate query per concept with a Live state list]
  q --> log[Changes written to state_log]
  j --> t[Evaluate triggers of Live contracts]
  t --> r[One agent_run job per trigger that fires]
```

1. On a schedule, inside the limits of each data source, a job reads the state of the records of each concept that has a Live state list, one aggregate query per concept, and writes the changes it sees to `state_log` (architecture section 6.6). The interval is an organization setting, 15 minutes by default (A-046).
2. The same job evaluates the triggers of Live contracts: a record that entered a state or stayed in it too long; a rule that matched. Each trigger that fires creates an `agent_run` job.
3. Schedules, questions, API calls and tasks from other agents create runs directly.

A trigger starts an agent and does nothing else. It is defined in one place, the contract of its agent; the process map only shows it (D-149). Six types: State, Rule, Schedule, Question, API call, Agent task (FR-AGT-16, D-178). Version 1 has no real-time trigger and says so in the contract.

After an action run succeeds, the next check sees the new state of the record and logs it (FR-ACT-07).

## Consequences

- Process statistics are computed in SQL through the data plane from the state history (D-023, FR-PRO-03).
- The gate suite "Triggers" proves each of the six types starts its agent once per event and never twice, inside the limits of the data source.
- A trigger fires only as often as the check runs: a client sees a delay up to the interval.

## Open Points

- Architecture section 6.6 says the state check job evaluates rule triggers ("a rule that matched"). Architecture section 6.3 step 5 runs rules as their own scheduled jobs, and FR-RUL-06 says a rule run that finds new matches emits an event that can start agents. The kit does not say which of the two starts an agent on a rule.
