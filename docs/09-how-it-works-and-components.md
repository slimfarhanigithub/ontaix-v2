# Ontaix V2 — How it works, its components, and what each source gave

Research of 2026-11-25. Three sources were read again: the code and the approvals of Ontaix v1, the
documents of Apollo (for their lessons only), and the README of NVIDIA Auto Ontology. Then the
public documentation and the published studies of section 9. A fact from the web is as published
on that date and names its source. The trials of wave 0 verify by measurement what was only read
here.

## 1. In one page

Ontaix is the place where a company describes its business once, in its own words, and where
everything that uses this description — people, metrics and AI agents — is governed.

The research of November 2026 confirmed the structure decided with the owner: workspaces, items,
connections, releases, three interfaces, six rules. It changed how five parts work and added three
small things. The work of 2 and 3 December 2026 brought the items to nine and closed the loop
from a state to an action (section 9a).

| Changed | In one sentence |
|---|---|
| Who writes the SQL | A language model drafts the structure of a rule or a metric; the platform compiles the SQL. |
| How Ask answers | Four steps: certified, compiled, drafted and checked, refused. |
| How a query reaches a data source | Planned first; a query on one data source runs whole in that data source. |
| How agents receive events | By webhook or by cursor; the gateway keeps no session. |
| Which model reads client content | Chosen by evaluation for the EU data zone, not fixed in code. |

| Added | In one sentence |
|---|---|
| "Not evaluated" | A rule counts the records it could not judge, instead of hiding them. |
| Target questions and the value report | The questions the business set, the share answered, and one report that proves it. |
| An open exchange format | Certified metrics exported as an Apache Ossie file (Should). |

## 2. How it works, end to end

| Step | What happens | What guarantees it |
|---|---|---|
| 1. Knowledge | Transcripts, recordings and documents are uploaded once. The digest turns them into statements — a concept and its definition, a property, a relationship, a state or a transition, a rule, a metric — shown beside the material. A person corrects them by asking; every version is kept. | Every statement keeps its sentence, speaker and time. Nothing enters a model without a person. Nothing changes a statement without Apply. Ontologies read the version in use. |
| 2. Data source and dataset | A data source is a read-only connection to a client system, with its limits. A dataset is the tables and columns a model may read. Discovery drafts the bindings — concept to table, property to column, relationship to join — and the states of a concept. | One door to client data. No row is stored. Each drafted binding is checked by our own queries on the real data before a person sees it. |
| 3. Ontology | Statements and bindings arrive as proposals. An owner approves or rejects. The model grows on the canvas, with the states of its concepts and the transitions between them. | A concept has one home. A second definition is a conflict, never a copy. A record has one state at a time. |
| 4. Meaning | A builder writes a rule or a metric as a sentence. A language model drafts its structure. The compiler builds the SQL. Tests run on real rows. | No language model writes or runs the SQL of a rule or a metric. A rule says how many records it did not evaluate. Meaning names concepts, properties and states, never a table. |
| 5. Release | A tested, immutable snapshot goes Live for a domain product. Rollback is one action. | No check can be overridden. The SQL of every rule and metric is rebuilt from the pinned bindings and tested again. |
| 6. App | A builder connects an app to one ontology or several and chooses its audience. The owners approve. The app is published. | The audience reads the Live releases, inside the app only, with its row filter. |
| 7. Ask | A business user asks in their own words. The answer shows its mark, its definition and how it was worked out. | Four steps, in order: a certified definition; a selection the platform compiles; a drafted query checked against the ontology; a refusal that names what is missing. |
| 8. Process | A process is the map of the transitions between states, as designed and as observed: records in each state, records and median duration of each transition, deviations. | Every figure is computed at the data source for the chosen period. A state without data says so and enters no measure. |
| 9. Agents | A team agent works under a contract: what starts it, what it reads, and each action Automatic, Requires approval or Not allowed. A trigger — a state, a rule, a schedule, a question, an API call — starts it. A personal agent is a stored recipe for one person. | Every call passes the gateway and the contract. A trigger starts an agent and nothing else. |
| 10. Action | An action is one change in a client system, on one record: its transition, its conditions, its permissions. A person or an agent requests it; where approval is required, the approver sees the current and the new value. | Only an action writes, through a target of its own, never through a data source. An approved action survives a restart and runs exactly once. No value of a record is stored. |
| 11. Improve and prove | Agents make recommendations; the owner accepts or dismisses; the result is measured. The ledger, the coverage of target questions and the value report show what the model brought. | Every figure opens its query. Money appears only through a rate the client certified. |
| 12. Keep and move | Every item has one definition, a JSON document. It is exported and imported as a file, and committed to the client's Git repository at each release, approval and publication. | A definition holds no row, no credential and no client identifier. Nothing specific to a client lives in code. |

## 3. The components

| Layer | Component | What it does | Built with | Comes from |
|---|---|---|---|---|
| Experience | Studio: one shell, eight areas | One navigation, one layout, in English | React, TypeScript, the v1 design system | Ontaix v1, restructured |
| Core | API | The only writer: workspaces and connections, knowledge, model, proposals, releases, apps, agents' registry, value, audit | Python, FastAPI, PostgreSQL | Ontaix v1, extended |
| Meaning | Compiler | Builds SQL from a selection and the release: names by lookup, values as parameters, row filter first | Our own package on sqlglot | New; idea from Apollo and from semantic layers |
| Meaning | Release catalog | The one read model for Ask, apps, agents and the gateway, keyed by release | PostgreSQL | New; Apollo's draft, publish, rollback |
| Data | Data plane and policy engine | The only component that reaches client data sources: validates, scopes, plans, limits, runs, logs | Python, sqlglot | New |
| Data | Federation | One connection path to every data source; passes a single-source query through whole; joins across data sources within limits | Trino (trial) | New |
| Data | Connectors | Read-only definitions of data sources; the fallback if federation fails its trial | Python | Ontaix v1 |
| Intelligence | Engine | Drafts bindings from catalog and data; drafts queries for the third step of Ask; says when a question cannot be answered | NVIDIA Auto Ontology behind our adapter, tested in wave 0 and replaced only with the owner's approval (D-186); a native implementation as the baseline | NVIDIA |
| Intelligence | Model adapter | Chooses the model by purpose, tier and data zone; caps cost; keeps hashes, not prompts | The v1 clients, extended | Ontaix v1; tiers from NVIDIA |
| Intelligence | Retrieval index | Matches a question to a certified definition, a statement to an existing concept, a duplicate to its original | pgvector in PostgreSQL | NVIDIA's design |
| Intelligence | Speech and OCR | Recordings to text with speakers; scanned pages to text | Adapters | Ontaix v1, extended |
| Agents | Gateway | The one door for agents: identity, contract check, metering, approvals, events | Python, Model Context Protocol and REST | New; v1 had a health check |
| Agents | Agent runtime | Runs the agents built in Ontaix through the same gateway as outside agents | Pydantic AI behind our adapter | New |
| Agents | Channels | In-app message, email, signed webhook | Adapters | New |
| Reliability | Worker and jobs | Durable jobs with leases and a step journal; schedules; outbox | PostgreSQL | Ontaix v1's runner, extended; idea of durable approvals from Apollo |
| Trust | Audit chain | Append-only, hash-chained, verifiable | PostgreSQL | Ontaix v1 and Apollo |
| Trust | Telemetry | Traces, metrics, logs, cost | OpenTelemetry | Planned in v1 |
| Storage | System of record, object store, secret store | Model, releases, results, jobs; material and evidence packs; credentials | PostgreSQL 16; adapters | Ontaix v1 |
| Delivery | Infrastructure and pipelines | Environments from code, the same chart on any Kubernetes | Terraform, Helm, CI | Ontaix v1, production added |

## 4. The best of the three

### Ontaix v1 — the code that already works

| Taken | How |
|---|---|
| Capture by sentence, voice, document and ontology file, in English, measured by evaluations | Carried as code; documents now enter through knowledge |
| Proposals and approval, versions, exports, sign-in, organizations, audit, cost caps | Carried as code |
| The canvas, the proposal bar, the design system | Carried; moved into the layout system |
| Learning from human decisions | Carried: capture improves with each approval and rejection |
| The owner's rule: a page ships with its server side or not at all | A rule of the project |

Left behind: the demo animation and the seeded companies (nothing hints at a demo), floating panels.

### NVIDIA Auto Ontology — the engine and four ideas

| Taken | How |
|---|---|
| The draft of a model from the catalog and the data: profiles, keys, joins, descriptions | Used as the discovery engine, behind our interface, and for an ontology started from a dataset (FR-DAT-22). It is tested in wave 0 and replaced or reduced only with the owner's approval (D-186) |
| The checks around a drafted query, and the honest "cannot answer" | Kept in our data plane for the third step of Ask, with one more check: every join must be an approved one |
| Certification by people, with real questions | Target questions, answer tests, approval and release |
| Model roles: reasoning, non-reasoning, embedding, re-ranking | Tiers per purpose in the model adapter |
| Terms indexed with embeddings in PostgreSQL | The retrieval index |
| An open exchange format (Ossie) | Export of certified metrics (Should) |

Left behind: its web application, its sign-in, its chat and its own execution path. Its README does
not describe release versions or row-level security; both are ours.

### Apollo — ideas only, rebuilt as new code

| Taken | How |
|---|---|
| What is approved is a grammar, not a statement: the model picks, the platform builds the query | The compiler |
| Code checks, the model explains; a rule may answer "not evaluated" | Rules run by the platform; the count of records it could not judge |
| Human approvals that survive a restart | Approvals as durable state, executed exactly once |
| A trace that tells the truth; a tamper-evident audit | The platform writes the trace; the hash-chained audit |
| Knowledge confirmed by a person; draft, publish, rollback | Proposals and releases |
| Start from a decision, validate on real cases, measure coverage and reuse | Target questions, measures of health |
| Measure the value, not only the platform | The value report |
| Trust that is calibrated | Marks that say what to do, confidence in bands, one order of explanation |

Left behind: its code and its graph database, its channel into other chat products, a portal forked
for each client.

## 5. What makes it efficient

- **For the client's databases.** A stored value that is still current is served without a query.
  A query on one data source runs whole in that data source, so only the result travels. A query
  across data sources is planned first and refused if it would move too many rows. Timeouts, row
  limits, time windows, a daily budget, a replica address and a Pause control apply to every
  query.
- **For the cost of language models.** No model takes part in running a rule, a metric or a
  personal agent. Each purpose uses the smallest tier that does the job. Matching is done by the
  index before any model is called. A resumed job never repeats a model call.
- **For the people.** Timed targets, measured by scripted runs: a first approved concept from a
  transcript in under 20 minutes; a first app in under 10; a first certified answer in under 2; a
  first personal agent in under 3.
- **For the team that builds it.** One compiler serves rules, metrics, personal agents and Ask.
  One pipeline serves every query. One catalog serves every reader.

## 6. What makes it clear to use

- One pattern for the nine types of item: New, choose the type, a short creation page, the item's
  editor.
- Fixed regions: navigation, work, one inspector. No panel floats over the work.
- Business users see apps, never a workspace or a folder.
- Two marks, each with what to do: Certified — you can rely on it; Generated — read how it was
  worked out first.
- "How this was worked out" in one order everywhere: what was counted, how in plain words, where
  the data comes from, what to keep in mind, the query. The words come from the platform.
- Confidence in three bands with an action, never a percentage.
- An approval says what happens, to how many records, and whether it can be undone.
- The inbox counts only what waits for me.
- The product says what it cannot do: no data, cannot answer, not evaluated, cannot join.

## 7. How it proves its value

| When | Proof | Where |
|---|---|---|
| While the model is built | Target questions and their coverage; tests on real rows; "not evaluated" shown, not hidden | Ontology › Test and release |
| When people use it | Marks on every answer; flags and how they ended; the demand list of what had no certified answer | Apps; Governance › Value |
| When agents work | Cost per outcome; approvals requested, given, executed; incidents stopped; tasks between agents with their trace | Monitor and Governance |
| For the sponsor | The ledger — gained, protected, saved, each with its method — and the value report for a period | Governance › Value |
| For an auditor | The evidence pack with its integrity proof | Any metric, rule, agent or release |
| For us, on every build | The six proofs and the gate suites on the reference data | `docs/05` |

Published measures support the first claim, that the model is what makes answers right:

- A language model that writes SQL directly on an enterprise schema answered 16% of the questions
  correctly; with a knowledge-graph representation of the same database, 54% (Sequeda, Allemang
  and Jacob, 2023).
- With a check of each query against the ontology and a repair step, a follow-up study reports
  72% correct, 8% answered "I don't know", and 20% wrong.
- On real private data warehouses, models off the shelf perform poorly (the BEAVER benchmark).
- Through a semantic layer that compiles the SQL, one vendor's own 2026 benchmark reports 98% to
  100% on the questions its model covers, against 84% to 90% for SQL written by the model. It
  is a small benchmark, eleven questions, and the layer answers only what was modelled. A paired
  study on three models reports 17 to 23 points more when a description of the semantic layer
  is added to the prompt.

This is why Ask goes certified first, compiled second, drafted third, and refuses rather than
guesses; and why the proof P2 measures the same model with and without the ontology.

## 8. What the research changed

| Decision | Before | Now |
|---|---|---|
| D-055 | A model drafted the structure and the SQL of a rule or a metric | A model drafts the structure; the compiler writes the SQL, rebuilt at each release |
| D-056 | Ask: certified, else a generated query, else a refusal | Ask in four steps, with a check of joins on the drafted path |
| D-057 | Every query through the federation layer in one dialect | Planned first; a single-source query passed through whole |
| D-058, D-059 | Matching and reuse of results not specified | Stored results served; one retrieval index in PostgreSQL |
| D-060 | A rule counted its matches | A rule also counts what it could not judge |
| D-061, D-062 | Answer tests, a ledger, an assessment | Plus target questions, coverage, measures of health, a value report; the assessment is Later (D-090) |
| D-063 | Marks and evidence | Plus what to do for each mark, one order of explanation, confidence in bands |
| D-064 | MCP with a stream of events | The 2026-07-28 revision; events by webhook or cursor |
| D-065, D-066 | Leases; agent runtime not chosen | Leases with a step journal; a typed agent library behind our adapter |
| D-067 | The capture model of v1 | The model for the EU data zone chosen by evaluation (trial T-006) |
| D-068 to D-070 | — | Ossie export (Should); AI transparency; pinned conventions for AI traces |
| D-071 | Sixteen weeks | Sixteen weeks: the compiler replaces planned work; three small stories added |

## 9. Findings and their sources

| Topic | What was found | Consequence |
|---|---|---|
| NVIDIA Auto Ontology | Three stages: generate a draft from catalog metadata and profiles, certify with real questions, answer in a loop of retrieve, run a query, submit. Names are checked against the catalog before a query runs; it reports that a question cannot be answered at its limit. Stored in PostgreSQL with pgvector. Eleven SQL engines, not SQL Server; its ingestion can tag personal data. Internal services must stay private. Apache-2.0. | Engine behind our adapter; SQL Server through federation; its checks kept in our data plane. https://github.com/NVIDIA/auto-ontology |
| Apache Ossie | The former Open Semantic Interchange, now an Apache incubating project: a declarative YAML standard for metrics, dimensions and joins. Read again on 2026-11-25: its repository lists no release, and the sample on its site carries the version 0.3.0.dev0. | Export only, as a Should; the version is pinned when the story starts (A-035). https://ossie.apache.org/ · https://github.com/apache/ossie |
| Accuracy of answers | See section 7. | The four steps of Ask; proof P2. https://arxiv.org/abs/2311.07509 · https://arxiv.org/abs/2405.11706 · https://arxiv.org/abs/2409.02038 · https://docs.getdbt.com/blog/semantic-layer-vs-text-to-sql-2026 · https://arxiv.org/pdf/2604.25149 |
| Trino push-down | The plan shows what is pushed down. A calculation inside an aggregate is not pushed; a join is pushed only inside one catalog. A pass-through table function runs a native query whole in the data source for the main relational connectors. | Plan check; routing; trial T-002. https://trino.io/docs/current/optimizer/pushdown.html · https://trino.io/blog/2022/07/22/polymorphic-table-functions |
| Access control in Trino | An Open Policy Agent plugin can decide access, row filters and column masks. | Not used for scopes: one rule set in our policy engine covers every route. Trino only separates organizations. https://trino.io/docs/current/security/opa-access-control.html |
| Model Context Protocol | The 2026-07-28 revision removes protocol sessions and the resumable stream; each request stands alone. It requires `server/discover` of every server, and replaces resource subscriptions by one `subscriptions/listen` stream. | Gateway without session, with `server/discover`; events by webhook or cursor, without that stream. https://modelcontextprotocol.io/specification/2026-07-28/changelog |
| Agent-to-agent protocol | Version 1.0 is stable and complements MCP: MCP joins an agent to tools, A2A joins an agent to an agent. Read on 17 December 2026: three bindings (JSON-RPC, gRPC, HTTP+JSON); an agent card at a well-known path, renamed between the 2025 versions and 1.0; a version header whose empty value is read as 0.3. Microsoft Copilot Studio connects an agent to an outside A2A agent by its endpoint and fills name and description from its card; a preview of November 2026 lets some of its agents be called over A2A 1.0, with a sign-in through Microsoft Entra ID. | Tasks between agents in version 1, in both directions, through the gateway, with the earlier wire format accepted (D-176 to D-187); trial T-004 settles the open points. https://a2a-protocol.org/latest/specification/ · https://learn.microsoft.com/microsoft-copilot-studio/add-agent-agent-to-agent · https://microsoft.github.io/mcscatblog/posts/call-ghcp-harness-agents-mcp-a2a/ · https://www.linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year |
| Agents of other platforms over MCP | Read on 4 December 2026: Microsoft Copilot Studio connects an agent to an existing MCP server with a wizard, over the streamable transport only, with no authentication, an API key or OAuth 2.0 — by dynamic registration or with a client registered by hand. | The two grants of D-174; no dynamic registration and no API key in version 1. https://learn.microsoft.com/en-us/microsoft-copilot-studio/mcp-add-existing-server-to-agent |
| Telemetry for AI | The OpenTelemetry conventions for generative AI and agents are still in development status. | Pinned to one version; nothing depends on them. https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-agent-spans/ |
| Durable work | DBOS Transact is an MIT library that keeps workflows and queues in PostgreSQL, with no separate server. | Examined; v1's leases kept, with a step journal. https://github.com/dbos-inc/dbos-transact-py |
| Agent runtime | Pydantic AI is MIT, model-agnostic, validates structured output, connects to MCP servers and supports durable execution engines. | Runtime of native agents, behind our adapter. https://pydantic.dev/docs/ai/ |
| Models and the EU data zone | The model of v1 decision 124 is offered in Microsoft Foundry on a global deployment only. The models of the same family that Azure hosts itself add a US data zone; none has an EU data zone. Their vendor lists regional processing in Europe through two other clouds and marks Foundry as coming soon. Models that Azure runs as first party offer an EU data zone. | Trial T-006; assumption A-026. https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/claude-models-hosting-comparison · https://claude.com/regional-compliance |
| EU AI Act | The transparency duties of Article 50 apply since 2 August 2026: people are told when they interact with an AI system; generated content is marked. | NFR-PRV-05; a legal review for the owner (A-027). https://digital-strategy.ec.europa.eu/en/policies/guidelines-ai-transparency-obligations |
| Process mining | The best-known Python library is published under AGPL-3.0. | D-023 confirmed: statistics in SQL. https://github.com/process-intelligence-solutions/pm4py |
| Vector search | pgvector is a supported extension of the managed PostgreSQL service we use. | The retrieval index needs no new store. https://learn.microsoft.com/en-us/azure/postgresql/extensions/how-to-use-pgvector |
| Speech | Fast transcription supports speaker separation and is listed for the region of v1. | Assumption A-012 holds; trial T-003 still measures quality. https://learn.microsoft.com/en-us/azure/ai-services/speech-service/fast-transcription-create |
| Power BI | An app gives its audience read-only access, managed apart from workspace roles. | The same model for our apps (D-042). https://learn.microsoft.com/en-us/power-bi/guidance/powerbi-implementation-planning-security-report-consumer-planning |
| The market | Microsoft's Fabric IQ is generally available since Build 2026 and puts an ontology item at the centre, open to agents through MCP; its documentation still marks the ontology item as preview. | The direction is confirmed; versions, tests and the release gate are where Ontaix differs. https://learn.microsoft.com/fabric/iq/overview |
| The market, December 2026 | Read on 4 December 2026: Databricks Genie Ontology is generally available; the software arbitrates between sources, and IT and data leaders own the ontology. Products that draw a process map live while people talk exist, and so does the replay of an agent on past cases. | Where Ontaix differs: the business owns the model; what people said is checked against the data and an owner resolves each gap (D-160); a model starts from knowledge or from data (D-161); the breakdown of a transcript is exact and can be read sentence by sentence (D-164 to D-173); the export is an open standard (D-159). https://www.databricks.com/blog/announcing-ga-genie-ontology · https://docs.databricks.com/aws/en/genie/genie-ontology |
| Power BI, object-level security | Tables and columns secured for a role are hidden from viewers without permission as if they did not exist; measures that use them are restricted too. | Restricted properties (FR-DAT-21, D-118). https://learn.microsoft.com/power-bi/enterprise/service-admin-ols |
| Power BI, translations | Metadata translations give the names of tables, columns and measures of a semantic model in each language. | Not taken: the product is in English only (D-131), and translations of the model are Later (FR-MOD-21). https://learn.microsoft.com/power-bi/guidance/multiple-language-translation |
| Microsoft Fabric, item recovery | A deleted item waits in the recycle bin of its workspace for 7 to 90 days, as the administrator sets, and can be restored. | Recycle bin (FR-WSP-18, D-122). https://learn.microsoft.com/fabric/admin/item-recovery |
| Palantir Foundry, object views | Every object type has a standard view, the central hub of information about one object. | The page of a record (FR-USE-09, D-124). https://www.palantir.com/docs/foundry/object-views/overview/ |
| dbt, model deprecation | A deprecation date announces when a model goes, and its consumers are warned until then. | Deprecation with a date (FR-MOD-22, D-121). https://docs.getdbt.com/reference/resource-properties/deprecation_date |
| MCP authorization | In the 2026-07-28 revision every MCP server must implement Protected Resource Metadata (RFC 9728) and accept only tokens issued for it. | The gateway as an OAuth 2.1 resource server (FR-GTW-02, D-116). https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization |
| Microsoft Entra Agent ID | Every agent has a human sponsor, accountable for its lifecycle, its access reviews and its retention. | Nothing without an owner; the review of agents (FR-GOV-08, FR-AGT-15, D-126). https://learn.microsoft.com/entra/agent-id/agent-owners-sponsors-managers |
| OWASP | The Top 10 for Agentic Applications, 2026 edition, published on 9 December 2025, lists the main risks of agents that plan and act. | The threat model of the gateway and the agents (NFR-SEC-03, D-117). https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/ |
| Microsoft Writing Style Guide | Crisp, clear and warm; sentence case; start with a verb; no end punctuation on short labels; contractions are fine. | The wording of the product (UX specification section 10, D-129). https://learn.microsoft.com/style-guide/top-10-tips-style-voice |

Read for their lessons, in the Apollo folder: `docs/adr/adr-018-composed-connector-query-shapes.md`,
`docs/adr/adr-024-class-data-fields-are-served-by-connector-tools.md`,
`docs/adr/adr-016-grounded-retrieval-onramp-vs-codified-process-ontology.md`,
`docs/adr/adr-005-ontology-authoring-rails.md`, `docs/invoicing-rule-scoping-snapshot.md`,
`docs/methodology/ontology-discovery-and-extraction.md`,
`docs/product-strategy/metrics-and-validation.md`, `Agentic-Solutions-UI-UX-best-practices.md`;
and, for the audit of 2026-11-26 (decisions D-112 to D-115),
`docs/implementation-artifacts/11-17-entitlement-partitioned-result-caching.md`,
`docs/implementation-artifacts/11-18-session-reauthorization-on-share-and-observe.md` and
`docs/implementation-artifacts/11-12-dual-subject-audit-attribution.md`.

## 9a. The items: nine, and what each source gave

On 26 November 2026 the first day was walked step by step with five types of item, and two
additions were recorded for later: Action, and templates. On 2 and 3 December the owner brought
both forward in another form and completed the set: Data source, Dataflow, Dataset; Knowledge,
Ontology; Process, Agent, Action; App (decisions D-135 to D-154).

Four products were compared for two qualities he asked for: a platform that scales, and that can
be integrated with anything.

| Product | Its best idea for scale and integration | In Ontaix |
|---|---|---|
| Ontaix v1 | People describe the business in their own words, and every change is a proposal; the model is exported in W3C formats; Helm and Terraform | Carried as code. W3C formats stay the exchange format of the meaning. |
| NVIDIA Auto Ontology | The model drafted from the data itself; eleven SQL engines; model roles on any compatible endpoint; read-only tools for agents with a check that a question can be answered | The engine behind our interface (trial T-001). Its model roles are the tiers of our model adapter. Not taken: its web application, its chat, its execution path. |
| Palantir | The ontology is the interface of everything: applications and agents read objects and run actions through it; actions write to any system by webhook; tables can stay where they are; states, transitions and automations on object types | One gateway for agents and applications; actions by REST API or signed webhook; live datasets; states, transitions and triggers in the model; one portable definition per item. Not taken: a data lake and an index of our own, streaming, many builder tools. |
| Apollo | A platform, not an application: what is specific to a client stays outside the code and comes through enforced contracts; outside solutions call the platform, never the reverse; durable approvals and a truthful trace | The gateway, the registry, the contract, durable approvals and the audit chain were already taken. Reinforced as rules: no code per client; one door out; one door in for data. |

Six rules follow, each a requirement: one door out (FR-GTW-08); actions reach any system in two
ways (FR-ACT-02); one door in for data (FR-DAT-02); one definition per item (FR-WSP-20); meaning
never names a table (NFR-PRT-05); scale by adding instances and by leaving heavy work in the
client's platform (NFR-PRF-05).

Not added: reports and dashboards (owner's decision D-040); a workflow item (D-136); separate
items for rules and metrics, which are released with their ontology; a data lake, an object
index, streaming, connectors to business applications and an SDK per language, which the client's
own platforms already give.

Sources, read on 2 and 3 December 2026: the engine's repository (commit a12fec7); Apollo's
decision records, for their ideas only; https://www.palantir.com/docs/foundry/ontology/core-concepts,
https://www.palantir.com/docs/foundry/ontology-sdk/overview,
https://www.palantir.com/docs/foundry/action-types/webhooks,
https://www.palantir.com/docs/foundry/data-integration/virtual-tables/,
https://learn.microsoft.com/en-us/fabric/iq/ontology/overview.

## 10. For the owner

1. **The model for the EU data zone.** Trial T-006 measures, in wave 0, which deployment that
   guarantees the EU data zone captures as well as the model of v1. If none passes, the owner
   chooses: a second cloud contract for the model, another model, or waiting (assumption A-026).
2. **A legal review** of how the EU AI Act classifies Ontaix, before the pilot (assumption A-027).
   The product already carries the notices of Article 50.
3. **The plan.** Thirty-two weeks for version 1 and thirty-seven for version 1.1, as an estimate
   (A-044), where the plan of November had sixteen. The gates and the reports are the same.
4. **A system that accepts a change.** The pilot needs one interface of the client — an API, or
   its automation tool — to receive the first action; without one, the pilot runs with messages.
