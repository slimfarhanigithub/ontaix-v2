# Ontaix V2 — The first month

What follows the first day, in the same organization and on the same reference data: the
workspace Operations, the ontology Operations with its domain product Supply chain, the data
source ERP and its dataset ERP purchasing, the metric On-time delivery rate, the rule Late
delivery, the group Buyers and the app Supply chain.

The first day ends with one domain product Live, one app published, a flag, a suggestion, three
lines of demand and one conflict that waits for a Governor (`docs/10-the-first-day.md`). The first
month closes them, then uses what waves 4 to 6 add: a process measured on the data, an agent of
the team started by a state, an action approved by a person and run once in the client's system,
a recommendation, the value report, the Git repository, the check of what people said against
the data, and an agent built elsewhere that sends a task to an agent of Ontaix.

This scenario is the owner's acceptance of wave 6. It is also the script of an end-to-end test
that runs every night from wave 6 (test plan, suite "The first month"), and the second half of the
dry run before the pilot. It uses only what the requirements hold. Its screens are in
`design/screens/`, with every other window of the product; its pages are specified in
`docs/03-ux-specification.md`.

The people: the person of the first day, who is Administrator, Builder and Owner; a Governor; a
buyer, who is a member of Buyers and a named approver; an Auditor. Each step names the role that
acts.

## 1. The steps

### Part 1 — What came back from the first day

| # | Role | Page | The person | Ontaix |
|---|---|---|---|---|
| 1 | Owner | G-02 | Opens the flag on the rate of Brno. Answers the buyer, and keeps an answer test that guards the answer. | Tells the buyer the outcome; runs the test at every release (FR-ASK-05, FR-ASK-06). |
| 2 | Owner | G-02, B-10 | Approves the suggestion: "arrival" becomes another word for Inbound delivery. | Records a proposal of origin "suggestion"; tells the member (FR-MOD-15). |
| 3 | Governor | G-02, B-10 | Decides the conflict on Open order: one meaning, both under distinct names, or none. | Shows both sides with their sentences; puts what was decided in the draft (FR-CAP-09). |
| 4 | Owner | B-11 | Looks at the binding of Buyer, where two tables could fit, and chooses one. | Runs the same checks on the chosen table; coverage rises (FR-DAT-07, FR-DAT-09). |
| 5 | Builder, Owner | G-03, B-15 | From the demand list, on the line of the unconfirmed orders, chooses Define a rule: an order is unconfirmed when its supplier has not confirmed it within 2 working days. Adds one case that must match and one that must not. Approves. | Opens the rule already filled with the selection of the question; shows under the sentence the statement heard in knowledge, kept as evidence; compiles the query; shows the count and what it cannot judge (FR-VAL-04, FR-RUL-01, FR-RUL-02). |
| 6 | Builder, Owner, Governor | B-17, B-18 | Saves the answer of the third target question as expected. Sends Supply chain 1.1 to Test. Owner and Governor approve; Go Live. | Asks for the Governor because the release holds a decided conflict; lists in the impact the app Supply chain, its people and the personal agents it touches; the app reads 1.1 without republishing; coverage is 3 of 3 (FR-REL-03 to FR-REL-06, FR-APP-08, FR-ASK-11). |

### Part 2 — The process

| # | Role | Page | The person | Ontaix |
|---|---|---|---|---|
| 7 | Builder, Owner | B-70, B-71 | New › Process "Purchase to delivery", on the concept Purchase order. The map is drafted from the states approved on the first day and from the transitions heard in knowledge; the builder adds Inbound delivery as a second lane and submits for approval. The Owner approves. | Draws the states and the transitions; proposes to the Owner the transitions the ontology does not hold yet; the process is Live (FR-PRO-01, FR-PRO-02, FR-MOD-25). |
| 8 | Owner | B-71 | Switches to Observed, for the last month. | Computes at the data source the records in each state, and the records and the median duration of each transition; shows Records, Conformance and Median duration; lists two deviations, a skipped state and rework, each with View records; a state without data says so (FR-PRO-03 to FR-PRO-05). |

### Part 3 — An action and an agent of the team

| # | Role | Page | The person | Ontaix |
|---|---|---|---|---|
| 9 | Administrator | G-19 | In Admin portal › Channels, registers an email channel and tests it. | Sends one test message; lists the channel with no agent yet (FR-AGT-06). |
| 10 | Builder, Owner | B-80, B-81 | New › Action "Send order to supplier", on Purchase order, for the transition Approved to Sent. Gives it its target: the REST API of the ERP, with a service account of its own; Test connection. Condition: the order is Approved. Permissions: Buyers, and agents. Adds one test case that must be allowed and one that must be blocked; submits for approval; the Owner approves. | Shows the definition as four cards; previews the change on one order — property, current value, new value — and runs the test cases without writing anything; the action is Live (FR-ACT-01 to FR-ACT-05, FR-ACT-08). |
| 11 | Builder | B-71, B-40, B-41 | In the process view, selects the state Approved and chooses New agent: "Order follow-up", from the template Follow up on a state. Trigger: an order stays Approved for more than 3 days. Actions: Send order to supplier, Requires approval, assigned to Buyers; a message to the buyer, Automatic. Runs the tests; submits for approval. | Drafts the contract as five cards, the card Agents with "Allowed agents: None"; derives the class Supervised; replays the agent on the last 30 days and shows what it would have requested (FR-AGT-01, FR-AGT-02, FR-AGT-16, FR-PRO-06, FR-AGT-07). |
| 12 | Owner | G-02, B-41 | Reads the three lines of the contract and the replay. Approves the connections and registers the agent. | Asks for no Governor: no action is Automatic. Records the registration; the agent is Live (FR-AGT-03, FR-WSP-05). |
| 13 | Builder | B-51 | Attaches the agent to the app Supply chain, offers the action on the page of an order, and publishes the change. | Lists the agent of the team in the section Agents of the app, and shows the section Approvals to the audience from then on (FR-APP-02, FR-APP-03, FR-ACT-09). |
| 14 | — | — | Nobody acts. | The scheduled check finds orders that stayed Approved for more than 3 days; the trigger starts the agent; the agent requests the action for each order; the approvers are told in the app and by email (FR-AGT-16, FR-AGT-04, FR-AGT-05, FR-USE-07). |
| 15 | Buyer | U-07 | Opens one approval from the link of the email, on a phone. Reads the order, and for each property its current value and its new value. Approves. | Checks the conditions again; calls the ERP once, with an idempotency key; records the result and tells the buyer and the agent's owner; writes the trace (FR-ACT-05, FR-ACT-06, FR-USE-04, FR-USE-08). |
| 16 | Buyer | U-06 | Leaves another approval untouched. | After the delay of the contract, passes it to the next approver and shows it as escalated (FR-USE-05). |
| 17 | Owner | B-41, B-71 | Opens a run in Activity: the trigger, what was read, the tools called, the action requested, the approval, the cost and the duration. Opens Cost. Then opens the process map. | Shows the spend of the month against the budget of the contract; at the next check the order is in the state Sent, and the map counts the transition (FR-AGT-08, FR-AGT-10, FR-ACT-07). |
| 18 | Governor | G-10, G-14 | Finds the agent in the registry. Pauses it, then resumes it. Opens the list of actions. | Refuses the next call of the paused agent within 5 seconds; audits both; lists the action with its target, its status and its runs (FR-GOV-05, FR-AGT-09, FR-ACT-10, FR-ACT-11). |

### Part 4 — A recommendation

| # | Role | Page | The person | Ontaix |
|---|---|---|---|---|
| 19 | Builder, Owner | B-40, B-41 | Sets up the process analyst from its template; the Owner registers it. | Shows the class Read-only: the analyst makes recommendations and does nothing else (FR-AGT-13, FR-REC-01). |
| 20 | Owner | G-13, B-71 | Opens a recommendation on the transition where the supplier confirms the date: deliveries are late more often when the supplier never confirmed the date. | Shows the statement, the strength it computed itself, the figures, the replay with its reach and its cost, and what accepting would draft (FR-REC-02 to FR-REC-04). |
| 21 | Owner | G-13 | Accepts it. Dismisses another one, with a reason. | Fixes the measure — the certified metric On-time delivery rate — with its two periods; drafts ordinary proposals and changes nothing else; keeps the dismissed one and does not make it again (FR-REC-05 to FR-REC-08). |
| 22 | Owner | G-13, G-03 | After the follow-up period, reads the result. | Computes it with its method, before and after, and adds an entry to the value ledger (FR-REC-08, FR-VAL-01). |

### Part 5 — The value

| # | Role | Page | The person | Ontaix |
|---|---|---|---|---|
| 23 | Owner | G-03 | Opens Value: the ledger, then Coverage and health, then Demand. | Lists what was gained, protected and saved, each line with its method and its query; shows the coverage of the target questions, the time to Live and what is still asked without a certified answer (FR-VAL-01 to FR-VAL-04, FR-VAL-06, FR-VAL-10). |
| 24 | Governor | G-15 | Opens Cost for the agent. | Shows the money spent for each approval and each executed action; without a rate, business units only (FR-VAL-05, FR-VAL-02). |
| 25 | Owner | G-03 | Creates the value report of the month, as PDF and JSON. | Builds it from the product: every figure opens its source, and none is typed by hand (FR-VAL-09). |
| 26 | Auditor | G-17, G-18 | Verifies the audit log. Exports an evidence pack for the metric and one for the agent. | Checks the chain of hashes and reports the first broken link, if any; the packs hold definitions, lineage, tests, approvals, action runs and the audit extract (FR-AUD-02, FR-VAL-07). |

### Part 6 — The repository

| # | Role | Page | The person | Ontaix |
|---|---|---|---|---|
| 27 | Administrator | B-61 | Links the workspace Operations to a Git repository: Git provider, repository, branch, folder, access token. Tests the connection; chooses Connect and sync. | Commits the definitions of what is Live or published — the ontology release, the dataset, the process, the agent, the action, the app — in the name of the people who approved them; lists knowledge and the data source as Excluded; shows the sync in the history (FR-WSP-22). |

### Part 7 — What people said against the data

| # | Role | Page | The person | Ontaix |
|---|---|---|---|---|
| 28 | Owner | B-22, B-27 | Opens the statements of the workshop, then the section Conformance of the ontology. | Shows for each statement the verdict of the data — Confirmed, Contradicted with its records, No data — and lists the gaps: the statement "An order is approved before it is sent" is contradicted by the orders sent without approval; nobody described the orders that went back from Sent to Approved (FR-KNW-24, FR-MOD-27). |
| 29 | Owner | B-27 | Resolves the contradicted statement: the statement is right. Answers the question from the data. | Keeps the records as deviations on the process; saves the answer as a statement under the name of its author, in a new version of the knowledge; audits both (FR-MOD-27, FR-KNW-19). |
| 30 | Owner | B-27 | Creates the conformance report of the month, as PDF. | Builds it from the page: every figure opens its query (FR-VAL-08). |

### Part 8 — An agent built elsewhere, and a task between two agents

| # | Role | Page | The person | Ontaix |
|---|---|---|---|---|
| 31 | Builder, Owner | B-40, B-41 | New › Agent, Built elsewhere: gives the address of the agent card of the supplier scorecard, an agent of the purchasing team built on another platform; types its platform and its owner. Gives it read access to Supplier, Inbound delivery and the metric On-time delivery rate, and no action; the Owner registers it. | Reads the card and fills the name and the purpose; shows its version, its skills and its A2A address; creates its identity and shows its credentials once, under the grant chosen; derives the class Read-only (FR-AGT-19, FR-AGT-11, FR-GTW-02). |
| 32 | Builder, Owner | B-41 | On the process analyst, adds the trigger Agent task. In the contract of the supplier scorecard, card Agents, names the process analyst with the mode Automatic; the Owner of the process analyst approves the connection. | Gives the process analyst its A2A address and its card; shows the Effective access of a task — Supplier, Inbound delivery and the metric — and what is Not included: Purchase order, which the scorecard may not read (FR-AGT-18, FR-GTW-10). |
| 33 | Owner | B-41, G-04 | After the scorecard sent its first task, opens Activity on the process analyst, then the connection map. | Shows the run with the trigger "Agent task", the agent the task comes from, its text, what was read and what was returned; in that run no call reads Purchase order; the map joins the two agents (FR-AGT-08, FR-AGT-18, FR-GOV-04). |

## 2. What the scripted run asserts

- The action of step 15 runs exactly once, also when the services are restarted between the
  approval and the run: the test target receives one change (S4, proof P5).
- The agent never reads or does anything its contract does not name; a call outside it is refused
  with its reason and logged (S3). No value of a record is stored by the approval or by the run.
- The figures of the process map of step 8 equal the truth file.
- No language model evaluates the rule, computes the metric or sets the strength of the recommendation
  (S2).
- On the reference data, the recommendation of step 20 is the planted pattern, and the planted noise is
  never made (proof P6).
- Every figure of the value report opens its source in the product, and the report on the reference
  data equals its truth file (S1).
- A second person is needed only where the rules ask for one: the conflict of step 3 and the
  release of step 6. The Governor of step 18 and the Auditor of step 26 work on their own pages.
- In the run of step 33 every read outside the common part of the two contracts is refused, and
  the text returned by an agent changes nothing but the answer of the run (FR-AGT-18).
- The verdicts of step 28 equal the truth file, and the resolution of step 29 changes the model
  only through a proposal.
- No step needs a page that is not named above.
