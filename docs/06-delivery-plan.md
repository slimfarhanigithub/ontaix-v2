# Ontaix V2 — Delivery plan

A real project with a full team. The team is made of AI agents, one per role, under one
orchestrator. The owner is the only human.

## 1. How the project runs

- **Waves and gates.** Work is cut into six waves. A wave ends at a gate: a fixed list of proofs
  and checks. A wave that does not pass its gate is not finished, whatever the calendar says.
- **Contracts first.** Requirements, UX contract, API, schema, events and tool catalogue are
  written and reviewed before code in each area.
- **Depth before breadth.** A layer is finished — proven on the reference data, visible in the
  product, documented — before the next one starts to depend on it.
- **Three sources, each with its place.** Ontaix v1 is carried as code and stays the visual
  contract. Apollo gives ideas, rebuilt as new code. No source file is copied. The native
  engine handles discovery and query drafting behind our interface. The NVIDIA adapter
  remains available for comparisons ([ADR 0008](adr/0008-engine-adapter-and-trial.md)).
  Palantir gives the alignment of states, triggers and actions.
- **Nothing visible before it works.** A page ships with its server side or not at all.
- **Decisions do not wait.** The team decides and logs. The owner is contacted only for a sign-in,
  a spend above budget, a change of scope, a name, a blocked gate, or a change of engine.
- **Reports, not approvals.** At each gate the owner receives a one-page report: what passed, the
  decisions taken, cost to date, the pace measured and a forecast of the end date, risks, what
  comes next, and a link to try the product. A report holds only what the pipelines produced,
  each line with its run (decision D-093). He can stop or redirect at any time; his silence does
  not block the work.

## 2. The team

| Role | Owns | Delivers | Can block |
|---|---|---|---|
| Orchestrator and technical lead | Plan, merge queue, gates | Wave plans, gate reports | Any merge |
| Product owner | `docs/01`, `docs/02` | Refined stories, acceptance criteria, arbitration of scope inside the approved vision | A story that does not meet its criteria |
| UX designer | `docs/03`, `docs/ui-contract.md`, design tokens | Layout system, page specifications with all states, texts | — |
| UX reviewer | Usability | First-use walks, timed task runs, findings | Any screen |
| Architect | `contracts/`, `docs/adr/` | Contracts, ADRs, module boundaries | Any contract change |
| Back end: structure, model and releases | `apps/api` workspaces, model, proposals, releases | Workspaces, items and connections, item definitions with export, import and the Git integration, the OWL export, ontologies, the home of a concept and reuse, release model, checks, catalog | — |
| Back end: data | `apps/dataplane`, `packages/policy`, `packages/connectors`, `apps/api` data | Data sources, datasets, policy engine, the plan check and the routing of queries, discovery, the model and the process proposed from data, the measures of a BI model, bindings, checks, drift, lineage, scopes; in wave 9, dataflows | — |
| Back end: meaning | `apps/api` meaning, `packages/compiler` | The compiler, rules, metrics, states and transitions, processes and their measures | — |
| Back end: knowledge and capture | `apps/api` knowledge, capture | Knowledge material, transcription, the digest in its fixed order (relevance to the topic, statements with their parts, second reading, checks, questions), conformance with the data, proposals for connected ontologies, direct capture | — |
| Back end: ask and apps | `apps/api` ask, apps; `packages/engine` | Ask in its four steps, the retrieval index, target questions, answer tests, apps and publishing, questions across ontologies, engine adapter | — |
| Back end: agents and actions | `apps/gateway`, `apps/api` agents, actions | Gateway for agents and applications — MCP, REST and A2A — tasks between agents, agent cards, contracts, triggers, runs, actions and their targets, approvals, channels, cost, personal agents | — |
| Back end: improvement | `apps/api` recommendations, value | Detectors, replay, measurement, ledger, evidence packs, value report and measures of health | — |
| Front end: Workspaces | `apps/studio` workspaces | The shell with its rail and its panel, Workspaces, the creation page and the editor of each type of item on one pattern: Data source, Dataset, Knowledge, Ontology (Model, Data, Business logic, Test and release), Process, Agent, Action, App; Git integration; in wave 9, Dataflow | — |
| Front end: Apps, Home and Inbox | `apps/studio` apps | Home, the Inbox, Apps and, inside an app, Ask, Metrics, Agents with personal agents, Approvals, Model; phone layouts | — |
| Front end: Catalog, Monitor, Governance, Admin portal | `apps/studio` organization | Every page of the Catalog, of Monitor, of Governance and of the Admin portal; the list component; lineage and the connection map | — |
| QA | `tests/` | Reference data, proofs, end-to-end and screenshot suites, evaluations | Any merge |
| Security reviewer | `docs/security/` | Threat model, reviews, authorisation matrix, data map review | Any merge |
| Platform | `infra/`, `deploy/`, CI | Environments, pipelines, observability, backup, cost reports | A deployment |
| Technical writer | Help, runbooks | Help articles from the product as built, runbooks, release notes | — |

Rules: one area per agent; every change through a pull request; reviewers never author what they
review; at most three builders on one contract at once; only the platform agent touches cloud
resources, and only from the repository.

## 3. Waves

Version 1 is built in nine waves, W0 to W8. Wave 9 builds version 1.1 beside the pilot.

### W0 — Foundations (weeks 1–2)

- Create the repository; carry over Ontaix v1 (see `docs/08`); all v1 tests green in V2.
- Form the team: one agent definition per role, with its area and its rules.
- Contracts for all waves at outline level and for W1 in full; ADRs of architecture section 15;
  the schema of an item definition and its first two types, ontology and dataset.
- `docs/ui-contract.md` for the shell, Workspaces, Model, and W1 pages; the shell built: header,
  the rail of areas, the panel, inspector, command menu, states. The editor pattern of UX
  specification section 8.20 as shared components: picture area, inspector, proposal bar, list
  view.
- The upgrade of the v1 schema to the new structure: one workspace per organization, each v1
  company as an ontology in it. Workspaces opens on the workspace and its ontologies. The admin
  pages of v1 that stay move into the Catalog, Monitor, Governance and the Admin portal (US-001,
  US-025).
- The Studio's v1 canvas, proposal bar and proposals moved into the layout system (inspector tabs,
  canvas toolbar), inside the ontology editor. The demo animation and the seeded companies of v1
  removed from the product build. The visible name becomes Ontaix.
- The generator of the reference data and its truth file; the local stack with all data sources.
  Every automated run starts from a product that holds no organization.
- **Trials**: the engine; Trino and its two routes to a data source, with the SQL endpoint of
  Microsoft Fabric; the language model for the EU data zone — on the reference data and the v1
  gold sets, with a written decision for each; two agents built elsewhere against an early
  gateway, over MCP and over A2A, one of them built in Microsoft Copilot Studio (T-004).
  After T-001 failed two criteria, the owner delegated the engine choice. ADR 0008 records
  the selection of native under D-186. The external trial is still open.
- Pipelines: pull request, nightly, gate.
- The trace of requirements and acceptance criteria to their tests, produced by the pipeline.
- Stories: US-001, US-007, US-010, US-020 to US-022, US-025, US-140, US-141, US-147.

**Gate W0**: v1 behaviour intact in the new shell (v1 suites pass, new baselines approved by the UX
reviewer); a v1 database upgraded with its companies as ontologies in a workspace; reference data
reproducible from its seed; trial decisions recorded; contracts for W1 reviewed; the trace
produced by the pipeline; a cost estimate per environment.

### W1 — Structure, data and release (weeks 3–7)

- Workspaces, items and connections: creation of workspaces with their groups, folders, roles on a
  workspace, connection requests and approval, item Settings, the recycle bin, the connection map.
- Item definitions: one JSON document per item with a published schema; export and import.
- Several ontologies: the home of a concept, reuse by reference, conflicts on a second definition,
  several ontologies in one view.
- Data plane, policy engine, federation, the plan check and the routing of single-source queries,
  data source registration and limits, datasets with their history, discovery, bindings with
  checks, coverage, lineage, drift, row-level security, second connection mode. An ontology started
  from a dataset.
- Release model: snapshot, checks, approvals, Live pointer, rollback, comparison, re-checks, and
  the re-check of the ontologies that reuse a released concept.
- Access: single sign-on, two-step verification, Forgot password, session limits, groups, roles, scopes,
  restricted properties, policies; invitations by mail that SPF, DKIM and DMARC authenticate.
- Audit hash chain, with actor and subject. Home, the Inbox, Overview with the elements that have
  no owner, the lists of the Catalog and the settings of the Admin portal.
- On the model: the panel of a concept and its card, the "+" of the canvas, changes by hand with
  their impact; the export of an ontology in OWL.
- Stories: US-002 to US-006, US-008, US-023, US-030 to US-037, US-039 to US-043, US-130 to US-132,
  US-134, US-135, US-150 to US-155, US-157 to US-159, US-180, US-181, US-194, US-195, US-200,
  US-201.

**Gate W1**: proofs P1 and P3; data source limits suite; policy engine suite; plan check suite;
workspaces and connections suite; definitions suite (export, import, schema); own approval suite;
one home suite; restricted properties suite; recycle bin suite; OWL export suite; the creating
from data suite for an ontology; authorisation matrix and tenant
isolation for all W1 endpoints; audit chain suite; a domain product of the reference data taken
from Draft to Live and rolled back, and a second ontology that reuses one of its concepts,
through the product only.

### W2 — Knowledge and meaning (weeks 8–12)

- Knowledge: material (recordings, transcripts, documents), speakers, the statements beside the
  material, changes asked in the bar, versions and the version in use, connections, proposals for
  each connected ontology, conflicts and duplicates, material added later. The path of a knowledge
  item: the topic, the file page with the result of each sentence, the parts and the checks of a
  statement, questions, Summary; recordings kept until their statements are decided.
- Conformance: the verdict of the data on each statement, the gaps of an ontology and their
  resolution. The measures of a BI model as proposals of metrics.
- The compiler; rules, metrics and what they do not evaluate.
- States and transitions in the model: state lists proposed by discovery, their binding, the
  state log.
- Stories: US-011 to US-019, US-028, US-029, US-050 to US-052, US-060, US-061, US-182, US-203 to
  US-205, US-207 to US-210.

**Gate W2**: proof P4; compiler suite; not evaluated suite; knowledge suite, with its versions;
conformance suite;
states suite; the re-binding test of NFR-PRT-05; evaluations at their thresholds; the scripted
workshop taken from upload to an approved model in two ontologies, through the product only.

### W3 — Ask, apps and use (weeks 13–14)

- Ask in its four steps, the retrieval index, target questions and their coverage, answer tests,
  flags, demand recording.
- Apps: creation, connections, audience, content, preview, publishing, questions across ontologies.
- Apps and, inside an app, Ask, Metrics and Model; the page of a record; requests for
  access; notifications. Deprecation with a date and a replacement.
- The first steps of a new organization, and the first day as a scripted run.
- Stories: US-024, US-027, US-062, US-080 to US-089, US-156, US-160 to US-165.

**Gate W3**: proof P2; apps suite; stored results suite; deprecation suite; the page of a record
suite; the first-day suite in its wave 3 steps; usability runs of NFR-UXA-05; performance
targets for pages and answers; an app published to a group, through the product only.

### W4 — Process, agents and the gateway (weeks 15–18)

- Process as an item: the process view — one line per concept, states, steps with their verb,
  one shape for each kind, one figure at a time — designed and observed, the three figures,
  deviations; the list of processes and several processes at once; a process shown on the model
  and the switch between the two; a process proposed from data; the "+" on a step.
- Agents as items: the creation page, the contract as five cards, triggers of the five types of
  this wave,
  connections, the gateway for agents, identities, native runs, replay, trace, pause and resume,
  cost, review. Agents inside apps. The registry in Monitor.
- Stories: US-070 to US-072, US-090 to US-092, US-094 to US-099, US-133, US-196 to US-199, US-202.

**Gate W4**: process suite, equal to the truth file; triggers suite; the contract suite through
the gateway; the owners and access suite; the AI transparency suite.

### W5 — Actions, approvals and tasks between agents (weeks 19–24)

- Action as an item: definition, target system by REST API or signed webhook, conditions,
  permissions, preview, test cases, execution exactly once, pause and limits.
- Approvals in apps, by email link and on a phone; channels for messages.
- Agents built elsewhere and applications through the gateway: the OpenAPI description of each
  contract, `request action`, the API call trigger, the two grants.
- Tasks between agents over A2A, in both directions (decisions D-176 to D-187): the card Agents of
  the contract with its modes, the trigger Agent task, the effective access, an agent built
  elsewhere created from its agent card, the sign-in to an agent built elsewhere, the guards.
- Stories: US-093, US-100 to US-107, US-211 to US-214.

**Gate W5**: proof P5, with a write to a target system; actions suite; two outside agents and one
application through the gateway pass the contract suite; the tasks between agents suite and the
agent card and A2A suite; the threat model of the write path reviewed (NFR-SEC-09).

### W6 — Improvement, value and Git (weeks 25–27)

- Personal agents: the four templates, creation from a sentence, the replay on 30 days, limits,
  the registry, requests to a builder.
- Recommendations: detectors, strength, replay, acceptance, dismissal memory, measurement.
- Value: ledger, what-if, demand list, cost per outcome, incidents stopped, evidence packs, the
  value report and the measures of health; the conformance report. Recommendations in Governance
  and Cost in Monitor. App usage.
- Git integration: a workspace linked to a repository, definitions committed at each release,
  approval and publication, the sync history.
- A target and alert thresholds on a metric, and competing definitions from query history
  (Should). The first month as a scripted run (`docs/12-the-first-month.md`).
- Stories: US-038, US-053, US-064, US-110 to US-125, US-166 to US-174, US-206.

**Gate W6**: proof P6, and all six proofs together; the personal agents suite; the demand suite;
the value report suite; the Git integration suite; the first-day suite in its thirty steps and the
first-month suite; the suites "A real product", "Design system", "Wording and format" and
"Canvas"; every requirement of `docs/01` marked Must has a passing acceptance test, as the trace
shows.

### W7 — Hardening (weeks 28–30)

- Production environment from code; fixed outbound address; private link option; backup, restore,
  alert and security incident drills; runbooks; the software bill of materials and the notices of
  third-party components.
- Security review of the whole product, the write path of actions included; independent
  penetration test; fixes.
- Performance and scale tests at the targets (US-146); accessibility audit; wording review
  against UX specification section 10.
- Help as a menu — the article of each page, Contact support, About Ontaix — the links to the
  privacy notice and the terms of use, the sub-processors on the page Data processing, data map,
  security overview (US-148). Export and deletion of an organization. Release candidate.
- Users and groups from the client's identity provider by SCIM (US-009); the erasure of a person
  (US-149).
- Stories: US-009, US-142 to US-144, US-146, US-148, US-149.

**Gate W7**: provisioning and erasure suite; readiness list of test plan section 8; no open defect
of severity 1 to 3.

### W8 — Pilot (weeks 31–34)

- A first client organization, created empty: single sign-on, one workspace, one data source and
  its dataset, one knowledge item, one ontology with one domain product, one app published to a
  first group.
- Model, bind, define, release, ask; one process measured; one agent, one action with approval,
  recommendations — on production data.
- Daily review of findings; fixes within the test plan's delays.
- Story: US-145.

**Gate W8**: pilot success of test plan section 8; value ledger with one measured entry of each
type. Version 1 is released.

### W9 — Version 1.1 (weeks 31–39, beside the pilot)

- Dataflow as an item: the definition, the editor in three zones with its JSON view, scheduled
  refresh as a durable job, output as Apache Iceberg tables in an area per organization, quotas;
  datasets loaded by a dataflow (weeks 31–36).
- Changes from the repository: a commit on the linked branch arrives as proposals (weeks 37–39).
- The data policy, the data map, retention and erasure extended to stored tables.
- Stories: US-190 to US-193.

**Gate W9**: dataflow suite — refresh, swap, lineage, restricted properties and row-level
security on stored tables; the loaded dataset test of FR-DST-07; the repository changes suite; the
proofs of version 1 still pass. Version 1.1 is released.

## 4. Timeline and critical path

```text
Week   1-2   3-7     8-12    13-14  15-18   19-24     25-27  28-30  31-34   35-39
W0     ██
W1           █████
W2                   █████
W3                           ██
W4                                  ████
W5                                          ██████
W6                                                    ███
W7                                                           ███
W8                                                                  ████
W9                                                                  █████████████
```

Thirty-four weeks for version 1 and thirty-nine for version 1.1, as an estimate (assumptions A-044
and A-051): no wave has been run yet, and each gate report replaces it by a forecast from the pace
measured. The plan of 26 November 2026 had sixteen weeks. The scope of 2 and 3 December adds
sixteen (decision D-154): one week of foundations for the editor pattern and the definitions; two
weeks for datasets and definitions in W1; three for knowledge versions and states in W2, of which
Ask and apps are now a wave of their own; eight for the process item, triggers, actions and the
gateway for applications across W4 and W5; one for the Git integration in W6; one of hardening for
the write path. The scope of 17 December adds two, in W5 (decision D-187): tasks between agents in
both directions. What the owner asked between 3 and 17 December for the navigation, the process
view, the path of a knowledge item, conformance and creating from data is absorbed in the waves
that already build those pages, W1, W2 and W4; the gate reports say if it holds.

Critical path: trials (W0) → workspaces, data plane and release model (W1) → rules, metrics and
states (W2) → apps (W3) → process, agents and the gateway (W4) → actions and tasks between agents
(W5) → security and
production environment (W7) → client access approval (W8).

What can move the date:

| Event | Effect |
|---|---|
| Remaining native discovery gaps after T-001 | The initial plan allowed two weeks for a change of engine. Native was built during W0. Measure the remaining work on P1 and dataset-only discovery before revising the forecast. |
| Microsoft Copilot Studio, or its preview, does not accept our A2A door or our sign-in (trial T-004) | That platform connects over MCP only until it does; the other direction and the other platforms are not affected; stated in the product |
| Federation fails its trial | Single-source queries only in v1; no delay, reduced scope stated in the product |
| No Fabric, Databricks, Snowflake or BigQuery test account by week 5 | Those data source types move after v1 |
| No Power BI workspace with a semantic model for the tests by week 8 | The measures of a BI model (FR-DAT-19) move after v1; stated in the product |
| No deployment in the EU data zone passes the evaluations (trial T-006) | The owner chooses another route for the model; client content waits for it; work on the reference data continues |
| The pilot client has no interface to receive an action | The pilot runs its action through a signed webhook to the client's automation tool, or with messages only; stated in the pilot plan |
| The pilot client's security approval, which now covers a write | Sets the start of W8 more than our work does |
| The penetration test is ordered after week 26 | W7 waits for its report |
| Owner decisions that wait more than a day | Day for day on the wave concerned |
| The coding agent is stopped: a closed session, a computer that sleeps, a usage limit | Day for day, until the owner resumes the work |
| New scope | Goes to the backlog after v1, not into a wave |

## 5. Risks

| Risk | Mitigation |
|---|---|
| The engine underperforms or cannot be contained | Retain the adapter, repeat the measured criteria and take any further change to the owner (D-186). |
| An agent gets more rights by asking another agent, or agents loop | The effective access of both contracts, checked at every tool call; the chain and the depth of a task; tasks per day; the tasks between agents suite |
| The agent protocol moves again | One door, the gateway; two wire formats accepted; its contract pinned in `contracts/a2a.yaml` |
| Load on a client's production database | Query limits enforced in the data plane and at the session; replica preferred; Pause; proof suite |
| Language-model drafts are wrong | Drafts are never trusted: tests, owner approval, deterministic execution (S2); evaluations with thresholds |
| UI complexity returns | Layout rules in the contract; UX reviewer can block; screenshot suite |
| Several ontologies become several truths | A concept has one home; reuse by reference; a second definition is a conflict for a Governor; the one home suite |
| Items and connections confuse people | One pattern for the nine types, in four families; business users see apps only; usability runs on the flows knowledge to ontology and ontology to app |
| A wave grows | Depth before breadth; scope changes only through the owner |
| Cost of cloud and models | Caps per environment and per month; weekly cost report; owner approves production spend |
| One human owner | Reports, not approvals; decisions logged; clear escalation list |
| The model that captures best is not offered in the EU data zone | Model adapter by purpose and zone; trial T-006 in W0 on the v1 gold sets; the owner decides the route early |
| Young standards change: Apache Ossie, the conventions for AI traces, the agent protocol | Each is pinned to a version and kept at the edge of the system: one exporter, the names of spans, the protocol layer of the gateway |
| Everything before the pilot is proven on reference data that the team builds itself | Its generator and its truth file are written in wave 0, before the functions they test; it holds cryptic names, planted defects and one public data set not designed by us; the pilot on a real client's data is the first proof outside it, and each finding there becomes a permanent test |
| A team of agents has not built a product of this size alone before | Gates decide, not the calendar; reviewers that can block; the pace measured and a new forecast in every gate report (assumption A-044); the owner can stop or redirect at any gate |
| A write reaches a client system wrongly | One record per run; approval by default; conditions checked twice; a payload built from the definition; exactly once with an idempotency key; a target of its own with the smallest account; the threat model and the penetration test cover the write path |
| Nine types of item are more than a first user needs | The New menu groups them in four families; the first day uses five; each editor follows one pattern; usability runs at W3 and W6 |

## 6. The owner's part

1. Send the launch prompt once.
2. Sign in when a tool asks (cloud, source control), nothing else.
3. Read the gate reports; try the product if he wishes.
4. The owner delegated the T-001 choice under D-186. He retains decisions on future engine
   changes, the route for language models in the EU data zone if T-006 requires it, production
   spend (W7), the pilot client (W7) and changes of scope. He can also change a
   name that is in use: the areas, Home, Conformance, Summary, "records" (assumption A-054).
5. Order two outside services: the penetration test (assumption A-023) and a legal review of how
   the EU AI Act classifies Ontaix (assumption A-027).
6. Keep the work running. The coding agent works only while it runs on his computer; after a stop he
   pastes the resume prompt (`docs/prompts/01-resume.md`). `docs/reports/status.md` says at any
   time where the work stands.

## 7. Budget assumptions

To be replaced by the platform agent's estimate at gate W0 (see assumption A-006):

| Item | Assumed monthly cap |
|---|---|
| Cloud, dev and test | €1,200 |
| Language models, speech and OCR for development and evaluations | €1,500 |
| Cloud, production (from W7) | €1,800 |

The platform agent reports actual cost weekly. Spending above a cap needs the owner. The caps are
per month: with thirty-two weeks instead of sixteen, development and test run for about seven
and a half months instead of four.

The cost of the coding agent itself — the agents that build — is outside these caps and is not
estimated here: it depends on the owner's subscription (assumption A-037).

## 8. After version 1

Version 1.1 is wave 9: dataflows and loaded datasets, then changes from the repository (decisions
D-139 and D-151).

Then, in order of expected value: a library of templates that carries a domain product, without
data, from one client to the next (decision D-078), on top of the definitions that version 1
already exports; a relay installed at the client; more data source engines and API data sources,
the semantic models of BI tools other than Power BI among them; a tool of a third-party MCP
server as the target of
an action; running a process; free-design pages in apps and a live connection for BI tools;
inventory import from other agent registries; live synchronisation with other ontology products;
streaming data sources and triggers in real time; the comparison of answers with and without the
model (decision D-090); moving items between workspaces; installation in a client's own cloud;
import of Apache Ossie files; between agents, the other bindings of A2A, streaming, push
notifications and signed agent cards; following one record on the process view; a process
exported in BPMN; answers quoted from knowledge that was never modelled, each with its source and
date; blueprints for types of concept; an SDK per language for the gateway.
