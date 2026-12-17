# Ontaix V2 — Test and quality plan

Goal: a product a client uses on production data. "Bug free" has a precise meaning here: **no known
defect at release, every function proven by a test on real databases, and every defect ever found
turned into a permanent test.**

## 1. Definition of done

A story is done when all of this is true:

1. Every acceptance criterion is an automated test that names the story and its requirements.
2. An end-to-end test passes on the real stack (API, gateway, worker, data plane, engine,
   databases) with the reference data. No mock stands in for a component we own.
3. Every screen state of the UX specification (section 6.1) is built and in the screenshot suite.
4. Every string comes from the English message catalogue; accessibility checks pass.
5. The UX reviewer, QA and the security reviewer have approved; none authored the work.
6. Contracts, help text and the data map are updated.
7. No known defect remains on the story.
8. Nothing in it is imitated: no hard-coded result, no canned answer, no stub behind a page that
   looks finished; every test asserts real behaviour (decision D-093).

## 2. Test levels

| Level | What | Where it runs |
|---|---|---|
| Unit | Pure logic: parsing, policy decisions, state machines, hashing. | Every pull request |
| Contract | API against `openapi.yaml`; events against `events.yaml`; MCP tools against `mcp-tools.yaml`; database against `schema.sql`. A published interface is also tested at its previous version while that version is served (NFR-PRT-03). | Every pull request |
| Integration | Each module against real PostgreSQL, Trino and the test data sources. | Every pull request (subset), nightly (all) |
| End to end | The key flows of the UX specification, in a browser, on the full stack. | Every pull request (changed flows), nightly (all) |
| Screenshot | Every scene and state against its baseline, at 360, 1024 and 1440 px. | Every pull request |
| Proofs | The six proofs of section 4. | Nightly and at every gate |
| Evaluations | Quality of language-model steps against gold sets (section 5). | Nightly and at every gate |
| Authorisation matrix | Every role against every endpoint and tool; every connection status and every app audience against every read path; every restricted property and every stored result against every caller; tenant isolation on every table. | Nightly |
| Security | Static analysis, dependencies, secrets on every pull request; dynamic scan nightly; the tests of the agentic threat model (NFR-SEC-03) at every gate from W4; penetration test before the pilot. | As stated |
| Performance | The targets of NFR-PRF on the reference data. | Weekly and at gates W3 to W7 |
| Resilience | Restarts, lost leases, data source and model outages, restore. | Nightly (subset), gates |
| Usability | Scripted first-use runs of NFR-UXA-05; the UX review protocol. | Every story, gates |
| Upgrade | An Ontaix v1 database migrated to V2 with its model intact: its companies as ontologies in a first workspace, its document imports as knowledge. | W0 and every schema change |
| Trace | Each requirement of version 1 and each acceptance criterion against the tests that name it (US-147). | Every pull request, as a report; every gate, where a gap blocks |

## 3. The reference data

The reference data is what the automated tests read: databases that stand for the systems of a
client, built by a deterministic generator (`tests/reference-data/`), with a truth file that
states what every test must find. It holds purchasing, finance and warehouse data with the
cryptic names, the gaps and the defects of real systems. It is data, not a part of the product:
no organization, no person, no workspace and no item is seeded anywhere (decision D-153).

Every automated run starts from a product that holds no organization. It creates the
organization, the people, the workspaces and the items it needs through the product's own
interface, as a client does, and the truth file states what it must then find. The reference
data exists in the local, test and dev environments only, never in production.

### 3.1 Data sources

| Data source | Engine | Content | Character |
|---|---|---|---|
| `erp` | PostgreSQL 16 | suppliers, materials, plants, buyers, purchase orders and lines, order confirmations, inbound deliveries | Cryptic table and column names, as in a real ERP |
| `fin` | SQL Server 2022 | invoices and lines, credit notes, cost centres, budgets | Readable names; no payment table (a planted gap) |
| `wms` | MySQL 8 | warehouses, stock levels, goods receipts and lines, outbound deliveries | German column names |
| `contracts` | Parquet and CSV files | supplier contracts with penalty rates, price lists | Files, updated monthly |
| `tpch` | PostgreSQL 16 | The public TPC-H data set at scale factor 1 | Not designed by us: an independent check |

About one million rows in the company's own data sources. A seed fixes every value.

### 3.2 Workspaces, items and connections

The reference data is arranged as a client would arrange it. The truth file states every item, every
connection and who may see what.

| Workspace | Knowledge | Data sources | Ontology (domain products) | Apps (audience) |
|---|---|---|---|---|
| Operations | Purchase-to-pay workshops | `erp`, `wms`, `contracts` | Operations (Supply chain, Logistics, Quality) | Supply chain (buyers) · Procure to pay (buyers and controllers) |
| Finance | — | `fin` | Finance (Finance) | Finance (controllers) |
| Independent check | — | `tpch` | TPC-H (Orders) | Mixed check (testers) |

- **Reuse**: Supplier and Purchase order have their home in Operations. Finance reuses both by
  reference and adds its own relationships (Invoice bills Purchase order).
- **One knowledge, two ontologies**: the knowledge item of Operations is connected by both the
  Operations and the Finance ontologies, across workspaces.
- **Apps**: Supply chain is connected to Operations; Finance on Finance; Procure to pay on both;
  Mixed check on Operations and TPC-H, which share no concept.
- **Connection statuses**: one connection requested and not approved, one refused, one removed, each with the
  access it must not give.
- **Folders**: Operations is arranged in folders — Procurement, with a folder inside it, Data
  platform and Quality — and two items stay at the top level. The truth file states the place of
  every item.

### 3.3 What is planted

| Type | Planted | Used by |
|---|---|---|
| Bindings | The true concept, property and join for every element of the reference model: two ontologies, four domain products (Supply chain, Logistics, Quality; Finance). | P1 |
| Defects | Missing promised dates (3.0%); duplicate suppliers under name variants; orphan invoice lines; a stale table; a key that is not unique; a join whose two sides have different types. Exact counts in the truth file. | P1 |
| Rules | Twelve reference rules with their exact counts. | Rule tests |
| Metrics | Ten reference metrics with exact values by month and dimension. | P4 |
| Questions | Sixty questions with expected answers: 30 on certified definitions, 20 that need a generated query — 12 that a selection can express and 8 that need a drafted query — and 10 that must be refused (no data, out of scope, ambiguous), each in three wordings. Every question is asked inside an app; ten of the fifty that have an answer need both ontologies. The eight drafted ones are asked in apps that allow drafted answers; asked in an app that does not, they are refused with that reason. | P2 |
| Target questions | Twenty of the sixty questions are the target questions of the two ontologies, with the coverage expected at each planted release. | Value report |
| Not evaluated | The exact number of records each reference rule cannot evaluate — late delivery where the promised date is missing, for example — and the records each reference metric excludes. | Not evaluated |
| States | The states of Purchase order and of Inbound delivery, with the exact number of records in each, and a scripted sequence of changes of state. | States, Triggers |
| Process | Purchase to delivery as states and transitions: the records in each state, the records and the median duration of each transition, a skipped state and rework, with exact figures for three periods. | Process |
| A target system | A test service that accepts the changes of actions, counts the calls it receives with their idempotency keys, and can be made to fail or to answer twice. | Actions, P5 |
| A repository | An empty Git repository of the test environment, read back after each sync. | Git integration |
| A real pattern | Deliveries are late far more often when the supplier never confirmed the date; a second approval that arrives after the order was sent. | P6 |
| Noise | A difference between weekdays that is within chance and on a small sample. | P6 |
| Schema changes | A script that drops a column, changes a type and renames a table. | P3 |
| Competing definitions | Two ways of computing "late delivery" in the query history of `erp`. | US-038 |
| Two processes | Purchase to delivery and Invoice to payment, described in the same workshop, with two triggers between them and one role that does steps in both. | Process, US-199 |
| Measures of a BI model | A semantic model with three measures: one equal to a metric of the reference model, one that computes "late delivery" by another date, one that no metric defines. | Creating from data, US-203 |
| An agent built elsewhere | A reference agent with an agent card and an A2A address, whose card can be changed by the test; a second one that connects over MCP only. | Tasks between agents; agent card and A2A |
| Knowledge | A scripted workshop with six speakers, as audio and as transcript, and three documents, one of them in French, whose statements come out in English with their excerpts in French. Expected statements by type, each with its parts and the origin of each part; three conflicts and four duplicates; planted side talk — the start and the end of the session, a break, two exchanges off the topic — and the result expected for every sentence; three parts that nobody says, each expected as a question; the verdict the data must give to each statement; the proposals each of the two ontologies must receive; Supplier named in the workshop by both teams. A second transcript, added later, with the proposals it must add and those it must not repeat. | Knowledge tests |
| A second definition | A document in which Finance defines "Supplier" in its own words. | One home |
| Row-level security | Users limited to one plant, with their expected results, inside each app. | P2, authorisation |
| Restricted properties | The email address and the phone number of a supplier's contact, which discovery must propose to protect; a confidential property, the negotiated discount; the groups that may read each. | Restricted properties |
| Records | Three suppliers and two orders whose page is in the truth file: properties, related records with their totals, metric values split by them, rules matched at the last planted run. | The page of a record |
| Personal agents | Eight personal agents, two per template, with the messages each must send over 30 days of the generator's calendar. One whose person loses the app, one whose metric a release removes, one over the limit. | Personal agents |
| A gap | Concepts with no data anywhere (payment, penalty claims). | Refusals, demand list |

## 4. The six proofs

Each proof is an automated suite in `tests/proofs/`. A build that fails one does not pass a gate.

| Proof | Statement | Pass criteria |
|---|---|---|
| **P1 Discovery** | Discovery finds what we planted. | At least 90% of planted concept bindings and 85% of property bindings proposed; at least 85% of proposals correct; every planted defect reported with its exact count. |
| **P2 Answers** | Answers are right with the model, and the model is what makes them right. | All questions asked inside apps, ten across two ontologies. Certified questions: 100% correct. Generated questions: at least 80% correct; of the twelve a selection can express, at least eleven answered through the compiler; no drafted query runs with a table, column or join outside the release. Refusals: 10 of 10 refused with the right reason. Zero row outside any scope. The same language model without the model scores at least 30 points lower overall; both scores are recorded. |
| **P3 A broken data source** | A change in the data source never breaks things silently. | For each scripted change: a drift event within one check interval; dependent candidate blocked; dependent Live items "at risk"; owner notified; impact list exact. |
| **P4 One metric** | One definition, one value. | Ten metrics, three parameter sets, five consumers (Ask, Metrics, CSV export, gateway, a personal agent's message), in every app that shows the metric: identical values. Identical also when the value is served from a stored result and when it is computed, and through each route to the data source. |
| **P5 Durable approvals** | Nothing is lost, nothing happens twice. | With services killed at five defined points of an approval's life, twenty randomised runs: exactly one execution each, consistent statuses, complete audit trail. The executions are runs of an action: the target system of the test receives each change once, with its idempotency key. |
| **P6 Recommendations** | Agents find what is real and stay silent on noise. | Both planted patterns made with the correct strength and figures; the noise not made in ten consecutive scans; a dismissed recommendation not made again; an agent's attempt to set a strength or widen its own contract dismissed. |

Further gate suites:

| Suite | Pass criteria |
|---|---|
| Data source limits | Every limit of FR-DAT-05 enforced. |
| Policy engine | Hostile SQL, multiple statements, unknown columns, scope escapes: all refused. |
| Compiler | The same selection, catalog and release always give the same statement. A name outside the catalog is refused. Hostile values stay parameters. No selection widens a row filter. The conformance set gives equal results in every data source dialect and through the federation layer. |
| Plan check | A cross-source query whose plan would move more rows than the limit is refused before any row leaves a data source. A single-source statement from the compiler reaches its source as one statement. |
| Not evaluated | Each reference rule reports its exact count of records it cannot evaluate; each reference metric reports the records it excludes. |
| Definitions | The definition of every type of item validates against its published schema. A domain product exported and imported into an empty workspace, then bound to the same data, passes the same tests. A file of an unknown schema version is refused. No definition holds a row, a credential or an organization identifier. |
| States | Discovery proposes the planted state lists with their exact counts; a value mapped to no state is counted; the state log holds each scripted change once, with a hashed key and nothing else of the record. |
| Re-binding | One concept is bound to another dataset that holds the same data under other names: every rule, metric, transition and process of the reference model still passes, and only bindings changed (NFR-PRT-05). |
| Process | The records per state, the records and the median duration per transition, Conformance and each deviation equal the truth file for three periods. A state without data shows "No data" and enters no measure. |
| Triggers | Each of the six types starts its agent once per event and never twice; a trigger starts nothing but its agent; state and rule triggers stay inside the limits of the data source. |
| Actions | A request outside the permissions, outside the conditions or in the mode Not allowed is refused with its reason; conditions are checked again before the run; a test case and a preview write nothing; a paused action refuses; the daily limit holds; the payload holds only what the definition names; no value of a record is stored; every request, approval and run is audited. |
| Git integration | The first sync and each release, approval and publication commit the expected files to a test repository, in the name of the approver; knowledge, data sources, credentials and rows never appear in it; a failed push is retried and shown; Disconnect leaves the repository unchanged. |
| Workspaces and connections | No read without an approved connection, for every connection status and every read path; removing a connection shows its exact impact; an archived workspace is read-only and still serves what is connected to it; moving an item or a folder changes no connection, no access, no release and no link; a folder that is not empty cannot be deleted; a business user never sees a folder. |
| One home | The second definition of Supplier ends as reuse or as a conflict for a Governor, never as two concepts; a change of the home re-checks the ontology that reuses it. |
| Knowledge | The scripted material produces the expected statements; each ontology receives its own proposals; nothing is proposed twice after the second transcript; outside the workspace the evidence excerpt is visible and the full material is not. Every sentence of a file has one result and the counts add up; no statement has an off-topic sentence as evidence; each statement shows the parts of its type; a statement without a quote does not exist; the four checks behind each confidence equal the truth file; changing the topic creates a version. |
| Conformance | Each statement the data can speak to receives the verdict of the truth file — Confirmed, Contradicted with its exact number of records, No data; the planted facts nobody said — a state value, a transition that is not designed, a metric computed in two ways — each become a question with its figure; each of the three resolutions does what it says and is audited; an answer becomes a statement under the name of its author; the report equals the page. |
| Creating from data | An ontology started from the reference dataset proposes at least 90% of the planted concepts, relationships and state lists, each with its table and its figures, and no definition; a process proposed from data holds exactly the transitions above the chosen share; the measures of the reference BI model arrive as the same, in conflict or new, as the truth file states; nothing enters the model without an approval. |
| OWL export | The exported file passes an OWL 2 validator; imported into an empty ontology it gives back the same concepts, properties, relationships and states; it holds no row, no binding and no credential; a restricted property is absent for a person who may not read it. |
| Tasks between agents | A task to an agent the contract does not name, in the mode Not allowed, beyond the depth of 3, to an agent already in the chain or beyond the tasks per day is refused with its reason; Requires approval waits for the approver, who sees the receiver and the text; in a run started by a task every read outside the common part of the two contracts is refused, both row filters apply and an action takes the stricter mode; a result that reads like an instruction changes nothing; a personal agent can neither send nor receive a task. |
| Agent card and A2A | An agent built elsewhere is created from the card of the reference agent; a card that changes its address, its skills or its authentication stops the tasks to that agent until its Owner accepts it; the card of an agent of Ontaix gives no skill without a token, and no list of agents is served without one; the A2A door answers SendMessage, GetTask and CancelTask in version 1.0 and in the earlier wire format; a caller with no registered identity is refused and listed; the secret used to sign in to an outside agent never appears in a response, a log or the database. |
| Apps | An app is visible to its audience and to nobody else; a group added to an audience sees nothing until the Owners approve; row filters hold inside every app; a draft change is invisible until published; unpublish is immediate; Mixed check answers within each ontology and says that it cannot join them. |
| Own approval | An Owner who writes a proposal approves it in the same action, and the audit log holds the proposal and the approval; the drafts of a sentence he types or says, the proposals from knowledge he connected and the bindings of a discovery he ran stay open until he approves them; a Builder who is not an Owner approves nothing; when the four-eyes policy asks for another person, the same action only proposes; a connection asked by an Owner of what is connected to follows the same rule. |
| Demand | Every must-refuse question and every question answered with the mark Generated appears in the demand list, grouped as the truth file states, each with what would certify it; a question answered with the mark Certified never appears there. |
| Audit chain | Any edit of a stored entry is detected. |
| Restricted properties | For a group that may not read it, a restricted property is absent from every read path — the model of an app, answers, records, exports, stored results, gateway results, the messages of personal agents — and from every prompt sent to a language model. A metric or a rule that uses it is refused to that group with its reason. |
| Stored results | A stored value is served only to a caller with the scope fingerprint it was computed for: two people with different row filters who ask the same metric each receive their own value; a change of row filter or of protection takes effect at the next request. |
| Recycle bin | A deleted item is unreadable by every read path at once and a deleted app leaves Use; an item on which another is connected cannot be deleted; restored within its period, an item returns with its folder, its connections as they were, its releases and its history; after the period it is purged, with an audit entry, and nothing else is. |
| Deprecation | A deprecated element works until its date and each of its users is told once; a release that removes it before its date while a Live app or agent reads it is refused. |
| The page of a record | The pages of the planted records equal the truth file, within the person's row filter; a record outside the scope is refused like an answer; nothing is stored. |
| Owners and access | An access request reaches the Administrators who can grant it, and granting adds the person to a group; an element whose owner group has no active member is an open risk and its approvals go to the Governors; an agent not confirmed by its review date is paused. |
| Provisioning and erasure | Users and groups are created, changed and deactivated through the SCIM 2.0 endpoint as the protocol defines; a deactivated user loses access at the next request. After the erasure of a person, no table holds their name, address or typed text, and the audit chain verifies. |
| Upgrade from v1, restore from backup | Model intact; nothing lost. Each v1 company is an ontology with its name and description; no company cell remains; every concept keeps its domain product; a concept whose parent was the company cell is a top-level concept; no role is wider after the upgrade than before it. |
| Personal agents | Each sends exactly its expected messages. None returns a row its person may not see, including after a change of role. None tells anyone but its person. The agent of a person who loses the app stops. An agent whose metric is removed pauses and says why. Limits hold. "Pause all" takes effect within 5 seconds. |
| An outside agent | Two agents built elsewhere pass the contract suite through the gateway, one under each grant — client credentials, and authorization code with PKCE — on the current revision of the protocol and on the previous one; one of the two is built in Microsoft Copilot Studio (D-175). Each also sends a task over A2A to an agent of Ontaix and receives one from it (D-185). Events arrive by webhook and by cursor, each once. The gateway serves its Protected Resource Metadata; a token issued for another audience is refused, and so is a client that is not registered. |
| Value report | The report of the reference data reproduces the figures of the truth file: usage, coverage of target questions, ledger, approvals, incidents stopped, reuse. Every figure opens its source. |
| AI transparency | Every Ask page, every agent message and every drafted element carries its notice; exported generated text carries its mark. |
| The first month | The steps of `docs/12-the-first-month.md` on the reference data, through the product only: the conflict decided, the rule from the demand list, the agent registered and released, one approval executed exactly once, one escalated, the planted pattern raised, validated and measured, the value report equal to the truth file. Runs every night from wave 6. |
| A real product | A new deployment holds no organization, and a new organization holds nothing: no workspace, no concept, no figure. No build holds a fixture, a mock or a seed, and no screen names a company. Every control of every scene is activated and answers: none does nothing. No scene shows a word that UX specification section 10 forbids, a placeholder or the promise of a later feature. |
| Design system | The token tests of v1 pass: no raw colour outside the tokens, every text pair at its contrast, the tokens of the code pinned to the stylesheet. One theme. At every scene, nothing floats over the work but what UX specification section 3 allows, and no dialog lacks its ×. |
| Wording and format | Every scene is read against UX specification section 10: no percent sign after a space, one date format and no date typed in a string, no status outside the fixed list, no line with more than one separator, no word of the "Not" column of section 10.4, every person field the name of the person who did the act. The message catalogue is checked by the same rules on every pull request. |
| Canvas | The canvas scenes of v1 pass in the new layout, the division of a cell compared frame by frame. New scenes: a concept without a parent appears in its region; an element waiting for approval is lighter; focus dims the rest and draws no ring; the coverage overlay dims a concept without data; two ontologies show with their hulls. |
| The first day | From an empty organization to a published app and a first certified answer by a member of its audience, through the product only: the thirty steps of `docs/10-the-first-day.md`, with one person holding three roles and with three people. Every page on the path shows its first-use state. Runs every night: from wave 3 with steps 1 to 27, step 29 and the Inbox of step 30; from wave 6 with all thirty steps (decision D-100). |

## 5. Evaluations of language-model steps

Language-model steps are measured, not trusted. Thresholds are initial values; they can be raised,
never lowered, and a change needs a line in the decisions log.

| Step | Gold set | Threshold |
|---|---|---|
| Sentence, voice and document capture | The v1 gold sets | No regression against v1 |
| Knowledge digest | The scripted workshop and documents | Precision 0.85, recall 0.80 on statements, by type; all three conflicts marked; a statement marked High is right 97 times in 100; no statement from a planted off-topic sentence; at most 2 in 100 sentences on topic marked Off topic; every part that nobody says raises its question and none is filled |
| Proposals from knowledge | The same, for the two connected ontologies | Precision 0.85, recall 0.80 on concepts and relationships per ontology; the four duplicates offered as "same as"; Supplier proposed with one home and one reuse |
| Rule drafting | Forty sentences with known counts | First draft correct for 90% |
| Metric drafting | Thirty sentences with known values | First draft correct for 85% |
| Match to a certified definition (Ask, step one) | The 30 certified questions, each in three wordings | The right metric or rule among the first three proposed for 95% |
| Selection (Ask, step two) | The 12 questions a selection can express, plus 40 on `tpch` | First selection correct for 90%; never an element outside the catalog |
| Query drafting (Ask) | The 20 generated questions, plus 40 on `tpch` | 80% correct; no query outside the release catalog |
| Model for the EU data zone (trial T-006) | The v1 gold sets and the knowledge digest set | No regression against the model of v1 |
| Refusal | The must-refuse questions | 100% |
| Recommendation wording | The planted patterns | Statement matches the computed figures in every case |
| Personal agent drafting | Forty sentences with the expected template and values | First draft correct for 90%; never a recipe outside the four templates |

Approved rules and metrics do not depend on these scores: once approved they are stored and run as
written (S2). The scores measure how much work the drafts save.

## 6. Defects

| Severity | Meaning | At release |
|---|---|---|
| 1 | Wrong figure, data exposed, action taken without approval, data lost, service down | None open |
| 2 | A function does not work or a status is misleading | None open |
| 3 | A function works with a workaround; an inaccurate text | None open |
| 4 | Cosmetic, with no effect on understanding | Listed in the release notes and accepted by the owner, or fixed |

- Every defect gets a failing test first, then the fix. The test stays.
- A test that fails without a code change is quarantined for at most 48 hours with a named owner.
  A proof is never quarantined.
- Nobody weakens a test or a threshold to pass a gate.

## 7. Environments and pipelines

| Pipeline | Runs | Blocks |
|---|---|---|
| Pull request | Lint, types, unit, contract, changed integration and end-to-end tests, screenshots, static and dependency scans | Merge |
| Nightly on `main` | Everything: all integration and end-to-end tests, proofs, evaluations, authorisation matrix, dynamic scan, resilience subset | The next day's merges until green |
| Gate | Nightly set, plus performance, restore, upgrade, usability runs, full review of open defects | The wave |
| Release | Gate set on the release candidate, signed images, deployment rehearsal on a clean environment | Production |

The local stack (`deploy/compose`) starts every component and the reference data with one command,
so that an agent reproduces any failure.

## 8. Readiness for the pilot

1. All gates passed; no open defect of severity 1 to 3.
2. Penetration test done; no open critical or high finding.
3. Production environment created from code, with restore tested, alerts firing in a drill and a
   security incident rehearsed with its runbook.
4. Data map, security overview, sub-processors, runbooks and help articles complete; the release
   carries its software bill of materials and third-party notices; the privacy notice, the terms
   of use and the support address are those of the operator (owner's documents).
5. A dry run: a new organization, a first workspace, a first knowledge item, a first data source,
   a first ontology with its target questions and a domain product Live, a first app published, a
   first agent, a first approval, a first recommendation, with a person who has never seen the
   product.
6. The value report of the dry run produced from the product, every figure opening its source.
7. The trace shows a passing test for every requirement of version 1 that is built, and the suite
   "A real product" passes on the build that goes to production.

The dry run follows `docs/10-the-first-day.md`, then `docs/12-the-first-month.md`, which adds the
agent, the approval, the recommendation and the value report.

Pilot success: one domain product Live on the client's production data, used through a published
app for two weeks, with no defect of severity 1 or 2 and every defect of severity 3 fixed within
two working days; and a value report that shows the coverage of the target questions agreed with
the client at the start.
