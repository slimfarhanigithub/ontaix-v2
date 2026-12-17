# Ontaix V2 — Architecture

This document fixes the structure of the system. The architect turns it into contracts
(`contracts/openapi.yaml`, `schema.sql`, `events.yaml`, `mcp-tools.yaml`) and architecture decision
records (`docs/adr/`) in wave 0. Where a choice depends on a measurement, it is marked **Trial** and
decided at the wave 0 gate.

## 1. Drivers

The six rules of `AGENTS.md` are architectural constraints:

| Rule | Consequence in the architecture |
|---|---|
| S1 Nothing invented | Every figure has a stored query reference; results carry release and data time. No seed data in any build: a deployment holds no organization until one is created. |
| S2 Model proposes, platform executes | Language models produce drafts only: the structure of a rule or a metric, never its SQL. The compiler builds the SQL and the data plane runs it. |
| S3 One door | One policy engine (`packages/policy`) and one data plane are the only path to read client data; the gateway is the only path for agents and applications; an action is the only path to change a client system. Each is enforced by network policy. |
| S4 Durable approvals | Postgres is the system of record for jobs, approvals and releases; leases, idempotency keys, outbox. |
| S5 No untested release | Releases are immutable snapshots with recorded checks; run time reads by release identifier. |
| S6 Says what it cannot do | "No data", "cannot answer", "cannot measure", "unavailable" are typed results in every contract. |

Hosting model: one deployment operated by the owner in his cloud environment, serving several
client organizations, connected read-only to their production databases. A change to a client
system leaves by one path only: an action, through a target of its own (section 6.6).

Product structure (see `docs/00-vision.md` section 4): an organization holds workspaces; a
workspace holds items of nine types — data source, dataflow (version 1.1), dataset, knowledge,
ontology, process, agent, action, app; items use each other through approved connections. One
shell serves everyone, with eight areas shown by role (FR-WSP-25): builders work in Workspaces,
business users open Apps, and Catalog, Monitor and Governance cover the organization.

## 2. System context

```mermaid
flowchart LR
  people[People: one shell, eight areas] --> studio[apps/studio]
  studio -->|HTTPS| api[apps/api]
  extagents[Agents built elsewhere and applications] -->|MCP / REST / A2A| gateway[apps/gateway]
  api --> pg[(PostgreSQL: system of record)]
  gateway --> api
  worker[apps/worker: durable jobs] --> pg
  subgraph zone ["Data plane zone: the only egress to clients"]
    dp[apps/dataplane: policy, compiler and execution] --> trino[Trino: federation]
    engine[Engine per organization] --> trino
    dp --> engine
  end
  api --> dp
  gateway --> dp
  worker --> dp
  trino -->|read-only, TLS, fixed address or private link| sources[(Client production databases)]
  api --> llm[Language models, speech, OCR in the EU data zone]
  api --> blob[(Object store)]
  api --> vault[(Secret store)]
  worker --> mail[Email and webhooks]
  worker -->|action: REST API or signed webhook| targets[(Client systems that accept a change)]
  worker -->|HTTPS| git[(Client Git repository)]
```

## 3. Components

| Component | Responsibility | Notes |
|---|---|---|
| `apps/studio` | The shell and its eight areas. Talks to `apps/api` only. | React 19, TypeScript, Vite. Carried, restructured to the layout system. |
| `apps/api` | The only writer of the system of record. Workspaces, items, their definitions and connections, knowledge, datasets, model, proposals, releases, capture, meaning, ask, apps, processes, agents' registry and contracts, actions, recommendations, value, identity, audit, administration. | FastAPI modular monolith. Carried, extended. |
| `apps/gateway` | The one door for agents and applications: token issue, MCP and REST tools, the A2A door for tasks between agents, the OpenAPI description of each contract, requests for actions, contract check, metering, approvals, event stream. Stateless. | New (v1 had a health check only). |
| `apps/worker` | Durable jobs: reading and digest of knowledge material, generation of proposals for connected ontologies, discovery, checks, drift, rule runs, metric refresh, state checks and the state log, the evaluation of triggers, process statistics, action runs, Git sync, release checks and re-checks of dependents, agent runs, replays, recommendation scans, measurements, reviews of agents, deprecation notices, exports of an organization, purges (the recycle bin among them), notifications. | New. Uses the lease pattern of v1's extraction runner, with a step journal (section 10). |
| `apps/dataplane` | The only component that reaches client data sources. Validates, scopes, plans, limits, executes and logs every query; reads metadata and profiles. Internal API only. | New. Embeds `packages/policy`, `packages/compiler` and `packages/connectors`. |
| `packages/compiler` | Builds the SQL of rules, metrics, personal agents, breakdowns and of step two of Ask from a selection and the release catalog. A pure function: no language model, no network (section 7a). | New. Idea from Apollo and from the semantic layers of the market. |
| Trino | Federation: the one connection path to the data sources; a data source type is one of its catalogs, set by configuration. Passes a single-source query through whole; joins across data sources within limits. | New. **Trial.** |
| Engine | Discovery of bindings, the drafted path of Ask, the check that a question can be answered. One isolated instance and store per organization. | NVIDIA Auto Ontology behind `packages/engine`. **Trial.** |
| Retrieval index | Embeddings of concepts, metrics, rules, statements and recommendations in PostgreSQL (pgvector): matches a question to certified definitions, a statement to a concept that already has a home, a duplicate to its original. | New. No extra store. |
| PostgreSQL 16 | System of record; job queue; outbox. | Carried. |
| Object store | Knowledge material (transcripts, recordings, documents), evidence packs; in version 1.1 the output tables of dataflows, as Apache Iceberg tables in an area per organization. Encrypted, with retention. | Adapter. |
| Secret store | Data source credentials, the service accounts of action targets, Git access tokens, signing keys, provider keys. | Adapter. |
| Language model, speech, OCR | Behind adapters, per purpose and tier, EU data zone for client content (section 12). Native agents run on a typed agent library behind the same adapter. | Adapters carried, extended. |

## 4. Module boundaries inside `apps/api`

One package per module; a module exposes services and owns its tables; modules talk through
services, never through each other's repositories.

`identity` (users, groups, sign-in, provisioning by SCIM, access requests, erasure) ·
`organizations` · `workspaces` (workspaces, folders, items, connections, the connection map, the
recycle bin) · `definitions` (the JSON definition of every item, its schemas, export, import, the
Git link and Git sync) · `knowledge` (material, sessions, digest, statements and their versions,
what each ontology made of them) · `model` (ontologies, domain products, concepts and their homes,
references, relationships, properties, states and transitions, deprecations) · `proposals` ·
`capture` (direct capture: typed and spoken capture, ontology files) · `data` (data sources,
datasets, discovery orchestration, bindings, checks, drift, lineage, row-level security, restricted
properties; in version 1.1, dataflows) · `meaning` (rules, metrics) · `processes` (the process item,
its measures and deviations) · `releases` · `ask` (questions, answers, flags, records) · `apps`
(content, audience, versions, publishing, usage) · `agents` (registry, contracts, triggers, runs,
personal agents, reviews) · `actions` (definitions, targets, conditions, permissions,
requests, runs) · `approvals` (the approvals of requested actions and of tasks between agents, their
events, channels) · `retrieval` (the retrieval index) · `recommendations` · `value` · `audit` ·
`admin` · `notifications`. The tables of conformance (`gap`, `gap_resolution`) belong to `model`,
since a gap belongs to one ontology and is resolved by its Owner; `statement_verdict` belongs to
`knowledge`. The tables of jobs (`job`, `job_step`, `schedule`) belong to `packages/jobs`, which
every module calls and no module reads directly.

The permission function is one pure function in `packages/policy`: given who asks, what and
where, and the grants of the caller (roles on scopes, approved connections, published apps,
restricted properties, row filters), it answers yes or no with the reason. `apps/api`,
`apps/gateway` and `apps/dataplane` all import it; the `identity` and `workspaces` modules load
the grants, and the gateway and the data plane receive them from the API. No module decides
access with code of its own.

`workspaces` owns what is common to the nine types: the item record (type, workspace, name,
status, access) and the connections. Each type keeps its own module and tables. Every other module
asks `workspaces` one question — "may this item use that one?" — and never reads the connection
tables itself.

## 5. Data model (logical)

Existing tables of v1 stay (`contracts/schema.sql` in `docs/v1/`), with one rename: `company`
becomes `ontology`. New tables, grouped:

| Group | Tables | Key rules |
|---|---|---|
| Workspaces | `workspace`, `workspace_role`, `folder`, `item`, `connection` | An item has one workspace and one type. A folder belongs to one workspace and has at most one parent, in the same workspace; the service limits the depth to five and refuses to delete a folder that is not empty. `item.folder_id` is empty at the top level. No permission, connection or release rule ever reads a folder: moving an item changes that one column and writes an audit entry. A connection links two items in an allowed direction only (FR-WSP-05): a dataset to its data source; an ontology to a knowledge item or to a dataset; a process, an agent or an app to an ontology; an action to the ontology of its concept; an agent to the actions it may request; an agent to the agents it may send tasks to; an app to the actions it offers. It carries its scope (domain products) and its status (requested, approved, refused, removed, and suspended while one of its items is in the recycle bin), and records who asked and who decided. A connection in any status but approved gives no access. The owner of the item connected to approves: for an ontology, the Owners of the domain products concerned; for an action, its Owner; for an agent that receives tasks, its Owner; for knowledge, data sources and datasets, an Administrator of their workspace. A connection to knowledge, to a data source or to a dataset asked by a Builder of the same workspace is approved at creation; a connection asked by an owner of what is connected to is approved in the same action, unless the four-eyes policy asks for another person (D-088); every other connection waits. When an item is purged, its suspended connections become removed. Creating a workspace or a domain product also creates its groups — administrators and builders, or owners — with the creator as first member. A deleted item keeps its row with `deleted_at`, `deleted_by` and `purge_at`: every read path leaves it out, its connections are suspended, and a job purges it at `purge_at`, with an audit entry (FR-WSP-18). |
| Definitions | `item_definition`, `git_link`, `git_sync` | Owned by the `definitions` module. `item_definition` holds, per item and version, the JSON document, its schema version and its hash; it holds no row of a client, no credential, no identifier of an organization, no group and no person (FR-WSP-20). What names groups or people — the owner and approval groups of an agent contract, the groups that may request an action, the audience of an app — lives in the access record of the item, outside its definition: export and Git sync never carry it, and an imported item cannot go Live until it is set again. `git_link` holds provider, repository, branch, folder and a reference to the token in the secret store; `git_sync` holds one row per sync: commit, person, items, result. |
| Knowledge | `knowledge`, `knowledge_file`, `knowledge_session`, `knowledge_speaker`, `knowledge_segment`, `knowledge_statement`, `statement_part`, `statement_check`, `statement_evidence`, `statement_use`, `statement_version`, `knowledge_question`, `statement_verdict` | Segments are never changed. A `statement_version` is the full list of statements after one applied change, with its author and reason; `knowledge.version_in_use` names the one that connected ontologies read (FR-KNW-13, FR-KNW-14). A segment holds speaker, start, end and text, or page and text. A statement has a type, its wording, a confidence and a fingerprint; its evidence points to segments. `statement_use` keeps, per ontology, what became of a statement (proposed, approved, rejected, discarded, nothing and why): it is the memory that stops a statement from being proposed twice. `knowledge.topic` is required. A segment has one `result` — used, no fact, off topic — and an off-topic segment is never evidence. `statement_part` holds, per statement, each part of its type with its value and its origin (said, inferred, not said); `statement_check` the four checks behind the confidence, five for a recording; `knowledge_question` a part that was not said, until it is answered; `statement_verdict` what the data says of a statement, with the number of records and the time of the check (FR-KNW-17 to FR-KNW-24). |
| Ontologies | `ontology` (v1 `company`, now an item), `concept_reference`, `deprecation` | A concept row belongs to one ontology and one domain product: its home. A reference lets another ontology use it; the reference holds no definition. The `model` service refuses to approve a concept whose label or alias already has a home in the organization: the outcome is reuse, or two concepts under distinct names decided by a Governor. Duplicates found by the upgrade of a v1 database are raised as conflicts, never merged silently. A deprecation holds element, date and replacement; the release check refuses to remove an element before its date while a Live app or agent reads it (FR-MOD-22). |
| Apps | `app`, `app_version`, `app_audience`, `app_content`, `app_agent`, `app_usage` | A published version is immutable: content, audience and connections as they were at publication. A group of the audience has a status (requested, approved, removed); only approved groups are published. `app.published_version_id` is what Apps reads. An attached agent must be registered and connected to one of the app's ontologies. Usage is counts per day, never question text. |
| Data sources | `data_source`, `data_source_secret_ref`, `data_source_limits`, `schema_snapshot`, `drift_event` | No credential in the database. One limits row per data source. |
| Datasets | `dataset`, `dataset_table`, `dataset_column`, `dataset_version` | A dataset belongs to one data source in version 1 and stores no row. A binding names a table and columns of a dataset. In version 1.1 `dataset.mode` is live or loaded, and a loaded dataset names the dataflow that feeds it. |
| States | `state_list`, `state`, `state_binding`, `transition`, `state_log` | Model elements, versioned and released like concepts. `state_binding` maps column values to states, or names the timestamp that proves each state. `state_log` holds, per organization: hashed record key, concept, old state, new state, time seen — nothing else of the record (FR-MOD-26). A `transition` has an optional name — it is then a step — an optional role, which is a concept, and an optional trigger: a state of a related concept (FR-MOD-25). |
| Bindings | `binding` (concept to a table of a dataset, property to column, relationship to join), `binding_check`, `discovery_run`, `binding_candidate` | A binding belongs to a draft; its checks are aggregates only. The binding of a concept names its key and, where a Builder chooses one, the property that labels each record (FR-USE-09). |
| Scopes | `row_filter`, `property_restriction` | Property values per group and concept. A restriction marks a property as personal data or confidential and lists the groups that may read it (FR-DAT-21). The scope fingerprint of a caller is a hash of its row filter predicates and of the restricted properties it may read; it keys every stored result. |
| Rules | `rule`, `rule_version`, `rule_test_case`, `rule_run`, `rule_match` | A version stores sentence and structure. The SQL compiled for a release is kept in the release catalog with its hash. A run stores the matches and the count of records it could not evaluate, by missing property. A match stores the business key of the record, nothing else; keys can be stored hashed by policy. |
| Metrics | `metric`, `metric_version`, `metric_test`, `metric_result` | A version stores sentence and structure; its SQL is compiled per release. A result stores value, parameters, release, data time, scope fingerprint, query hash and the count of records excluded. A result that is still current is served without a new query, and only to a caller with the same scope fingerprint (FR-MET-08). |
| Processes | `process`, `process_transition`, `process_stat`, `process_deviation` | A process is an item; `process_transition` names the transitions of the model that it maps. Statistics and deviations are aggregates per period: counts and durations, never rows. |
| Conformance | `gap`, `gap_resolution` | A gap belongs to one ontology and has a type — contradicted statement, statements in conflict, question from the data, open question — a figure, a status and an owner. A resolution records who resolved it, how and when; it is never deleted. The figure of a gap is an aggregate: no row of the client is stored (FR-MOD-27). |
| Releases | `release`, `release_item`, `release_check`, `release_approval`, `release_dependency`, `live_pointer`, `release_catalog_*` | A release is immutable. `live_pointer` holds one release per domain product. Catalog tables are the run-time read model, keyed by release. `release_dependency` records the home release each reused concept was tested with. |
| Ask | `question`, `answer_flag`, `answer_test`, `demand_item` | A question stores text, the app it was asked in, the step that answered it, the selection where there is one, references, query hash, mark; never result rows. An answer test can be marked as a target question of its ontology. A flag stores the question, the reason, the mark, the release and the query hash, never rows; the Owner who opens it sees the answer computed again with the Owner's own rights (FR-ASK-05). |
| Retrieval | `embedding` | Owned by the `retrieval` module. One row per concept, metric, rule, statement and recommendation: type, object, model, vector. Rebuilt when the embedding model changes. A restricted property never enters an embedding (FR-DAT-21). |
| Agents | `agent` (extended), `agent_identity`, `contract`, `contract_version`, `contract_permission`, `contract_trigger`, `contract_agent`, `agent_card`, `agent_outbound_auth`, `agent_task`, `agent_run`, `agent_step`, `agent_usage`, `agent_recipe`, `agent_request` | Permissions are rows, not only JSON, so that the policy engine checks them by lookup. A personal agent is an agent row of type personal, tied to one person and one app, with one recipe: template, parameters, schedule, channel. It has no permission rows of its own: each run uses the rights its person has at that moment. Every agent row has an owner group and a `review_due` date (FR-AGT-15). `contract_agent` names, per contract, each agent it may send a task to, with a mode; it is a permission row like the others. `agent_card` holds the card of an agent built elsewhere as approved, with its hash and the time it was read; `agent_outbound_auth` the scheme and a reference to the secret in the secret store, never the secret. `agent_task` links a task to the run it started, with the sender, the receiver, the chain of agents and its state (FR-AGT-18, FR-AGT-19, FR-GTW-11). |
| Approvals | `approval`, `approval_event`, `channel` | Owned by the `approvals` module. An approval belongs to one requested action or to one task between agents, never both; for a task it shows the receiver and the text. Its statuses are durable: requested, waiting, approved, rejected, expired, executed, failed. Escalation is an event of an approval that stays waiting, naming the approver it went to (FR-USE-05). A link in an email carries a random token kept only as a hash, bound to one approval and one approver, usable once until the approval's delay ends. A channel carries messages only and is addressed by identifier. |
| Actions | `action`, `action_version`, `action_target`, `action_condition`, `action_permission`, `action_test_case`, `action_request`, `action_run` | An action is an item. Its target holds the address and a reference to its service account in the secret store. `action_run.request_id` is unique: exactly once. A request and a run hold the record key and the names of the properties, never their values (FR-ACT-05). |
| Recommendations | `recommendation`, `recommendation_evidence`, `recommendation_measure` | A fingerprint column supports duplicates and refusal memory. |
| Value | `ledger_entry`, `rate`, `value_report` | A rate points to a certified metric. A report stores its period, its figures and the query behind each figure. |
| Jobs | `job`, `job_step`, `schedule` | Owned by `packages/jobs`. Leases with fencing (owner, epoch, until), attempts, idempotency key. `job_step` keeps the result of each completed step, which holds aggregates, keys or references only, never a client row. |
| Audit | `audit_entry` gains `prev_hash`, `hash` and `subject_id`; `audit_chain_head` | Append-only by trigger (carried); chained per organization. `audit_chain_head` also keeps the anchor of the chain: the sequence of the first entry kept and the hash its `prev_hash` must equal; a retention purge moves the anchor and is itself an entry (FR-AUD-03). An entry holds identifiers only: its actor and, where someone else's rights applied, its subject — never a name, an address or a text that a person typed (FR-AUD-01). |
| People | `user` (carried), `password_reset`, `access_request`, `scim_token` | Only `user` holds a person's name and email address; every other table refers to a person by identifier. Erasing a person deletes those fields, the text of their questions and messages, their personal agents and their notifications, and keeps the identifier, which no longer resolves to anyone: approvals, proposals and the audit chain stay valid (FR-ACC-10). A password reset holds a hashed token that works once, for one hour (FR-ACC-11). An access request holds the person, the object, the reason, the status and who decided (FR-ACC-09). A user or a group created by SCIM keeps its external identifier and is changed only by SCIM (FR-ACC-08). |

Every table carries `tenant_id` and is covered by row-level security (carried pattern).

Three rules that these tables carry. A concept has a parent or none: the company root of v1 is not
replaced, and the parent tree still serves division on the canvas, lineage and approval by branch
(decision D-104). A domain product stores its colour, one of the nine categorical colours of the
design system (FR-MOD-12). The risk class of a contract is computed from the modes of its actions
when it is read; it is never stored as typed text (FR-AGT-02).

Upgrade of a v1 database: each organization receives one workspace with its name; each v1 company
becomes an ontology item in it, with its name and description, while the company cell and the
relationships that tied every domain to it are not carried (decision D-080); the document imports
of a company become one knowledge item connected to that ontology, with their sentences kept as
evidence; v1 agents become agent items. Nothing is lost and no identifier changes. The workspace
and ontology steps of the upgrade are built in wave 0; the knowledge step arrives with the
knowledge tables in wave 2.

Two details of the upgrade. A concept whose parent was the company cell becomes a top-level
concept: its parent is empty, and its birth relationship to the company leaves with the cell. No
right widens (assumption A-038): a role on the tenant stays a role on the organization, a Builder
of the tenant becomes Builder of the first workspace, a role on a company becomes the same role on
its ontology, and a role on a domain family becomes that role on the domain product of that key in
each ontology. A Governor or an Auditor whose scope was narrower than the tenant is listed in the
upgrade report for an Administrator to decide, since V2 has both for the whole organization only.
The v1 setting that let Members propose changes is not carried: a Member has no right in a
workspace. In wave 0 the roles of v1 keep working on the scopes that correspond to theirs; the
role of Builder on a workspace is given in wave 1, when workspace roles exist.

## 6. Key flows

### 6.1 Knowledge to proposal
1. A Builder uploads material to a knowledge item. Each file goes to the object store; a job per
   file reads it — transcription with speakers for a recording, parsing for a transcript or a
   document — into segments.
2. A digest job reads the segments in a fixed order. Relevance: each sentence is read against the
   topic of the item, with the sentences around it, and marked on topic or off topic. Extraction:
   statements are made from the sentences on topic only, each with one fact, the parts of its type
   and the origin of each part; a sentence on topic that no statement uses has no fact. Second
   reading: an independent pass over the same sentences; a statement both passes find agrees. The
   platform — not a model — then runs the checks: the quote is in the material word for word,
   every name and number of the statement is in its quotes, the second reading agrees, the
   required parts are complete; it computes the confidence from them and drops a statement with
   no quote. A required part that was not said becomes a `knowledge_question`. The job merges
   statements that say the same thing and marks the statements in conflict inside the item.
3. An ontology is connected to the knowledge item; the connection is approved.
4. For each approved connection, a generation job turns statements into proposals for that
   ontology. It resolves each statement against the concepts of the organization (reuse of a
   concept that has a home), places new concepts in a domain product, and runs conflict and
   duplicate detection against the approved model and the open proposals. `statement_use` records
   the outcome.
5. Proposals reach the owner's queue; approval applies them to the draft of the domain product.
6. New material repeats steps 1, 2 and 4 for the new statements only.
7. Conformance: when a release of a connected ontology goes Live, once a day and on demand, a job
   asks the data plane, for each statement the data can speak to, one aggregate query — does a
   table hold the concept, a column the property, a join the relationship; is the order of the
   steps followed; can the rule or the metric be computed — and writes a `statement_verdict`. What
   the data shows and no statement explains becomes a `gap` of type question. An owner resolves
   each gap; a resolution changes the model only through a proposal.

Direct capture — a typed or spoken sentence on the canvas, an ontology file — goes through
`capture` and joins the flow at step 4 for one ontology, without a knowledge item.

### 6.2 Data source to binding
1. An Administrator registers a data source as an item of a workspace; credentials go to the secret
   store; a catalog is created in the data plane. The tables and columns chosen in the Scope step
   become its first dataset.
2. An ontology is connected to the dataset; the connection is approved. Discovery runs for that
   ontology on the tables of the dataset.
3. A discovery job asks the data plane for metadata and profiles (aggregates), then asks the engine
   for candidates. A column with few values that repeat becomes a candidate state list.
4. Each candidate is checked by our own queries (fill, keys, orphans, freshness) before it is shown.
5. Candidates become binding proposals; approval adds them to the draft.

### 6.3 Sentence to rule or metric
1. A language model drafts the structure from the sentence and the draft catalog: a selection of
   concepts, properties, operators, values, grouping and measure. It writes no SQL.
2. The compiler builds the SQL from the structure (section 7a). The data plane plans it and runs
   it for a count, for the records it cannot evaluate, and for the test cases.
3. The proposal holds sentence, structure, compiled SQL, counts and test results. Approval stores
   a version: sentence and structure.
4. At each release the compiler rebuilds the SQL from the pinned bindings and the tests run again.
   A change of binding therefore never needs a language model.
5. After release, the worker runs it on schedule; results are stored as counts, keys, values.

### 6.4 Release
1. "Send to Test" writes an immutable snapshot and fills the release catalog tables.
2. The worker runs every check against the candidate catalog and records results. One check is
   that every reused concept is Live in its home.
3. Approvals are collected. "Go Live" moves the live pointer in one transaction and emits an event.
4. Rollback moves the pointer back. Scheduled re-checks can mark a Live release "at risk".
5. The impact of a candidate lists everything that depends on what it changes: the ontologies that
   reuse its concepts, the apps and the agents connected to it, with their audiences.
6. When a release goes Live, a job re-checks every release that reuses its concepts against it
   (`release_dependency`). A failure marks the dependent "at risk" and notifies its Owner; it never
   changes the dependent silently.

### 6.5 Ask, inside an app
1. `ask` receives the question with the app it was asked in. It resolves the Live releases of the
   app's ontologies, limited to the app's connections and to what the person may read.
2. Step one, certified: the retrieval index proposes the certified metrics and rules closest to
   the question; a language model picks one or none and fills its parameters. A stored value that
   is still current is served at once (FR-MET-08).
3. Step two, compiled: a language model fills a selection from the release catalog; the compiler
   builds the SQL. Nothing the model wrote reaches the statement except values, as parameters.
4. Step three, drafted, where the app allows it: the engine drafts SQL from the release catalogs.
   The data plane checks it against the ontology — every table, column and join must be an
   approved one — and returns its errors to the engine at most three times.
5. Step four: a refusal that names what is missing; the question joins the demand list. A
   question answered at step two or three joins it too, under its selection (FR-VAL-04).
6. Across two ontologies, the only join points are the concepts they share by reference or by an
   approved equivalence. Where they share none, `ask` answers within each ontology and returns the
   typed result "cannot join" (S6).
7. The data plane adds the row filter, removes the restricted properties the person may not read,
   applies the limits, plans, executes, streams the result and logs the query.
8. The answer carries its mark, the step that built it, references, releases and data time.
   Questions about the meaning of a word are answered from the model, without a query.

### 6.5a App: from draft to published
1. A Builder creates the app and requests its connections and its audience; the Owners concerned
   approve both. When the Builder is an Owner of a connected domain product, the creation records
   the request and the approval together (D-088). A group added later is a new request; a group
   removed loses the app at once.
2. Preview runs the app through the same path as Apps, with the rights and row filter of a chosen
   member of the audience applied on top of the Builder's own: it never shows what the Builder
   may not read. The audit names the Builder as actor and the member as subject.
3. Publish checks that every connection and every group of the audience is approved and that at
   least one of the ontologies has a Live release, writes an immutable `app_version` and moves
   `app.published_version_id` in one transaction.
4. Apps lists, for a person, the published versions whose audience contains one of their groups.
5. Later changes go to the draft. Unpublish clears the pointer at once.

### 6.5b The page of a record

1. A row of an answer, a rule result or a breakdown carries the concept and the key of each record
   it names, and nothing else of it.
2. Opening the page builds, through the compiler and from the Live release: the properties of the
   record by its key; for each relationship of the concept, the first ten related records and their
   count; the certified metrics whose allowed dimensions include the concept, filtered on the
   record. The Live rules whose last run matched the key are read from `rule_match`.
3. Every statement runs through the query pipeline of the data plane with the person's rights, row
   scope and restricted properties. Nothing is stored; each read is logged like an answer.

### 6.6 State, trigger, agent, action
1. On a schedule, inside the limits of each data source, a job reads the state of the records of
   each concept that has a Live state list — one aggregate query per concept — and writes the
   changes it sees to `state_log`.
2. The same job evaluates the state triggers of Live contracts: a record that entered a state, or
   stayed in it too long. A rule trigger fires on the event of a rule run that found new matches
   (section 6.3, step 5; FR-RUL-06), never on the state check. Schedules, questions and API calls
   create runs directly.
   Each trigger that fires creates an `agent_run` job. The agent reads only the ontologies it is
   connected to.
3. The agent, native or external, calls gateway tools with its token; each call is checked against
   `contract_permission`, scope, rate and budget, then metered.
4. `request_action` names an action and a record. The `actions` service checks the permissions,
   the conditions and the mode of the caller's contract. Not allowed: refused with the reason.
   Requires approval: an `approval` is created and the run stops; the approver is notified and
   sees the current and the new value of each property, read at that moment.
5. Approval, or the mode Automatic, creates one `action_run` (unique per request). The worker
   checks the conditions again, builds the payload from the action's definition and calls the
   target — a REST API, or a signed webhook — with an idempotency key. It records the result.
6. A person who requests the same action from the page of a record enters at step 4.
7. At the next check of step 1 the new state of the record is seen and logged.

### 6.6c A task between two agents
1. An agent calls `send_task` with the name of the receiver and a text. The gateway checks
   `contract_agent` of the sender: Not allowed, or an agent that is not named, is refused with the
   reason; Requires approval creates an `approval` that shows the receiver and the text; Automatic
   goes on. It checks the chain — the receiver is not in it, the depth is at most 3 — and the
   tasks per day of the sender.
2. Receiver built in Ontaix: its contract must hold the trigger Agent task. The gateway creates an
   `agent_task` and one `agent_run`, whose token carries both contracts. Every tool call of that
   run is checked against the common part of the two contracts — data access, both row filters,
   and the stricter mode for an action — so the model of the receiver never reads what the sender
   may not.
3. Receiver built elsewhere: the gateway signs in with `agent_outbound_auth` and sends the task to
   the A2A address of its stored card. If the card read at that moment differs from the stored
   one in its address, its skills or its authentication, the task is held and the Owner is told.
4. A task that comes from an agent built elsewhere enters at the A2A address of the receiver,
   with the token of the sender, and goes through steps 1 and 2.
5. The result returns to the sender as content: it is passed to its model as untrusted text and
   cannot change a contract. The trace of each run names the other agent.

### 6.6b Definitions, export and Git sync
1. Saving an item writes its definition: one JSON document, validated against the schema of its
   type, with its version and hash.
2. Export writes the definitions of one item, or of one domain product and what is connected to
   it, to a file. Import validates each document and creates the items as drafts; bindings and
   connections are not carried.
3. When a workspace is linked to a repository, a release, an approval, a publication or a saved
   version of a dataset creates a `git_sync` job (FR-WSP-22). It writes one folder per item under
   the linked folder, commits in the name of the approver and pushes over HTTPS with the token of
   the secret store. Ontaix opens the connection; the Git server never calls Ontaix in version 1.
4. A sync that fails is retried by the job and shown on the page with its reason.

### 6.6a Personal agent
1. A business user writes a sentence or picks a template. A language model drafts the recipe from
   it; the person reviews the form. The recipe is replayed on the last 30 days, then stored.
2. On schedule, the worker runs the recipe. It first resolves what its person may read now: the
   app, the Live releases, the row filter. If the person no longer has the app, the agent stops.
3. The stored metric, rule or selection is compiled and runs through the data plane like any other
   query: same policy engine, same limits, same data source budget. No language model takes part. A
   question that was answered by a drafted query cannot become a recipe.
4. The condition is evaluated by the platform. A message goes to that person only, with its
   references. The run and its cost are recorded.
5. A personal agent has no tool, no plan and no gateway token: it cannot do anything a recipe does
   not describe.

### 6.7 Recommendation
1. The process analyst's detectors run as jobs on the Live catalog and process statistics; any
   registered agent can also call `propose_recommendation`.
2. The platform recomputes the evidence, assigns the strength, and runs the replay when data allows.
3. Validation drafts proposals and fixes the measure and periods; after release a job measures.

## 7. The engine and its adapter

`packages/engine` defines our own interface; the API never depends on a vendor's API.

```text
discover(scope)                      -> candidates for bindings, joins and new concepts
draft_query(question, catalog)       -> SQL text, the elements it used, a confidence
check_answerable(question, catalog)  -> answerable, or the missing elements
snapshot() / restore(snapshot)       -> the engine's model, for pinning in a release
health()
```

Two implementations:

1. **NVIDIA Auto Ontology** (Apache-2.0), one instance and store per organization, on the private
   network of the data plane, reading data sources only through Trino. We use its discovery and its
   query drafting. We never expose its own execution path: SQL it drafts is validated and executed
   by the data plane.
2. **Native**: metadata and profiles from the data plane, mapping and SQL drafting by a language
   model given the catalog, validated by the parser. It is also the "without the model" baseline
   when given the raw schema only.

**Trial (wave 0), on the reference data.** Keep the NVIDIA engine if all hold: it finds at least
90% of the planted bindings; its drafted SQL beats the native implementation on the question set;
it runs against Trino; its load on a data source stays within the query limits; it can return SQL
without executing it or its execution can be confined. When a criterion fails, the team does not
decide: the orchestrator sends the owner the trial report — each criterion, its measure, its run
— with the options (keep and fix, use it for discovery only, replace it with the native
implementation) and its advice. The engine is replaced or reduced only with the owner's approval
(decision D-186); the ADR records his decision. The native implementation is built whatever the
outcome, as the baseline, and the work that does not depend on the engine continues meanwhile.

Known gaps we cover ourselves, whatever the outcome: release versions, row-level security,
authentication of its internal services, and pinning of joins (its snapshot is stored in the
release).

Where the engine is used: discovery (6.2), the drafted path of Ask (6.5, step three) and
`check_answerable`. Rules, metrics, breakdowns and personal agents never pass through it: their
SQL comes from the compiler.

## 7a. The compiler

`packages/compiler` turns a selection into SQL. It is a pure function: no network, no database, no
language model.

```text
compile(selection, release_catalog, row_filter, dialect) -> SQL tree, parameters, elements used
explain(selection, release_catalog)                      -> the method in plain words
```

- **A selection** names things of the model, never things of a database: one scope concept,
  properties, conditions, grouping, one measure, a period and a time grain (FR-RUL-01, FR-MET-01).
  Operators are a closed set: equals, differs, in, greater, greater or equal, less, less or equal,
  between, is empty.
- **A condition** compares a property of the scope concept, or of a concept reached by a path of
  relationships, with one of: a value; another property; another property scaled by a percentage;
  a date property shifted by a number of days or of working days (Monday to Friday, no holiday
  calendar in version 1); the time the record has spent in its current state. A condition can also
  ask that a related record exists, or does not, through a relationship, with conditions of its
  own on that record.
- **A measure** is a count of records, the sum or the average of a property, the difference in days
  between two date properties, the share of records that meet a condition, or the ratio of two
  such measures.
- **Names by lookup.** The compiler looks each concept, property and relationship up in the release
  catalog and writes the table, column and join stored there. A name that is not in the catalog is
  a refusal, never a string passed through.
- **Values are parameters.** A value, a percentage and a number of days never become statement
  text. Working days are counted by an expression the compiler writes for each dialect.
- **Scope first.** The row filter is composed before anything else. A condition of the selection is
  joined to it with AND and cannot widen it.
- **Paths by lookup.** Each step of a path is a relationship of the release catalog with an
  approved join binding; a step without one is a refusal. The time in a state is read from the
  timestamp a state binding names or from the state log; where neither exists, the condition is a
  refusal that says the time cannot be measured (S6).
- **Counts of what is left out.** For a rule the compiler also builds the count of records whose
  needed values are missing — in either property of a comparison, in the date that is shifted, in
  the state time — reported as "not evaluated" by missing property; for a metric, the count of
  records excluded. A share or a ratio whose denominator is zero is the typed result "cannot be
  measured", never zero.
- **One tree, several dialects.** The compiler builds a syntax tree (sqlglot) and writes it in the
  federation dialect or in the dialect of one data source (section 8).
- **Stored once.** A rule or a metric stores its sentence and its structure. Its SQL is built at
  each release from the pinned bindings, kept in the release catalog with its hash, and tested
  there. Two consumers of the same definition, parameters and release always get the same
  statement (FR-MET-04).
- **Plain words.** `explain` writes the method of a selection from templates, in English. No
  language model writes an explanation of a figure (FR-ASK-12).
- **Audit.** The log of a query holds the hash of the selection, the elements used, the release
  and the hash of the statement.

The compiler serves rules, metrics, breakdowns, what-if, personal agents and step two of Ask. The
idea comes from Apollo's lesson on connectors — what is approved is a grammar, not a statement —
and from the semantic layers of the market, where a model picks governed elements and an engine
writes the joins (`docs/09-how-it-works-and-components.md`, section 7).

## 8. The data plane

- **Only door.** Kubernetes network policy lets only the data plane zone reach client addresses,
  through a fixed outbound address or a private link. API, gateway and worker cannot.
- **Federation.** Trino presents every data source as a catalog. It is the one connection path to
  the data sources. Our own policy engine, not Trino, applies permissions and row filters, so that
  one rule set covers every route; Trino's access control only keeps each organization on its own
  catalogs.
- **Routing.** A query on one data source is passed through whole, in the dialect of that data
  source (Trino's pass-through table function), so the data source does all the work and only the
  result travels. A query across data sources runs in Trino. Only statements built by the compiler
  are passed through; a drafted query always runs through Trino's own planner. **Trial:** per
  connector, pass-through against Trino's own push-down on the conformance set: equal results,
  rows moved, time, behaviour on tables of ten million rows, limits and cancellation. Fallback if
  federation fails the trial: direct connectors, single-source queries only, and cross-source
  questions refused with their reason (S6).
- **Query pipeline**, for every query from any caller:
  1. Parse (sqlglot). Reject anything but one SELECT. A statement from the compiler arrives as a
     tree and is not parsed again.
  2. Resolve every table and column against the release catalog of the caller. Reject unknown ones.
     In a drafted query every join must be an approved relationship binding.
  3. Check the caller's permission and contract for each concept and property.
  4. Inject the row filter predicates. Remove the restricted properties the caller may not read; a
     statement that needs one is refused, with its reason in business words.
  5. Plan: ask the federation layer for the plan without running it. Refuse a cross-source query
     whose filters are not applied at the data source or whose rows to move exceed the limit.
  6. Apply limits: row limit, timeout, concurrency, time window, daily budget of the data source.
  7. Execute; stream; never persist rows unless the organization policy allows a stated use.
  8. Log: caller, release, query hash, selection hash, plan summary, references, duration, row
     count, outcome.
- **Protection of the client.** Limits are enforced before submission and at the data source session
  where the driver allows (statement timeout). Pause refuses new queries and cancels
  running ones.
- **Semantic models of BI tools** (FR-DAT-19). A connector reads a semantic model of Power BI
  through the interfaces of the service: the names and the definitions of its measures, and, for
  the comparison with the model, the value of a measure for a period. It is read-only, goes
  through the same limits and log as every data source, and stores no row.
- **Metadata and profiles.** Schema snapshots and aggregate checks are run through the same
  pipeline with a system caller, inside the allowed windows.
- **Stored results.** Metric values and rule counts are stored with their parameters, release,
  data time and the scope fingerprint of the caller they were computed for. A request for a value
  that is stored and still current is answered without a query to the data source, but only for a
  caller with the same fingerprint: two people with different row filters never share a stored
  value. It is the cheapest protection of a client's production database.

## 9. The gateway

- Protocols: MCP for agents and REST for applications, with the same tools, described in
  `contracts/mcp-tools.yaml`; and A2A for tasks between agents, described in `contracts/a2a.yaml`.
  For each contract the gateway serves the OpenAPI description of what that contract allows,
  generated from the Live releases (FR-GTW-08). The MCP side follows the 2026-07-28 revision:
  streamable HTTP, no protocol session, each request complete in itself, so any instance serves
  any request. Clients on the 2025-11-25 revision are accepted during v1.
- Identity: each registered agent is a pre-registered client of the authorization server of
  Ontaix, which issues short-lived signed tokens (15 minutes) that carry organization, agent and
  contract version. The gateway is an OAuth 2.1 resource server, as the authorization part of the
  MCP revision requires: it publishes its Protected Resource Metadata (RFC 9728) and accepts only
  tokens whose audience is the gateway (RFC 8707). Signing keys rotate. An agent built elsewhere
  receives its token under one of two grants, chosen when it is created: client credentials, or
  authorization code with PKCE, a registered redirect address and refresh tokens. There is no
  dynamic client registration and no API key in version 1 (decision D-174). The gateway address
  must be reachable from the platform of the agent.
- Versions: the REST API, the MCP tools, the webhooks and the SCIM endpoint are versioned. A
  breaking change is a new version; the previous one is served for at least six months, and each
  of its responses carries a notice with the date it ends (NFR-PRT-03). A deprecated element of a
  model adds the same type of notice to every response that uses it (FR-MOD-22).
- Tools are generated from the Live releases of the ontologies the agent is connected to and
  filtered by the contract: `search_concepts`, `get_concept`, `list_metrics`, `get_metric`,
  `check_rule`, `ask`, `propose_change`, `propose_recommendation`, `request_action`,
  `get_approval`, `get_events`, and `start_agent` for the API call trigger. `request_action` is
  the only tool that leads to a change in a client system (section 6.6); no tool writes to the
  model. `send_task` hands a task to an agent the contract names (section 6.6c).
- A2A (decisions D-176 to D-185): the gateway is the only A2A door, in both directions. Each agent
  with the trigger Agent task has its own address under the gateway and its agent card, generated
  from its contract: without a token the card gives name, purpose, version, address and
  authentication; with a token, the skills; there is no list of agents without a token. Version 1
  serves A2A 1.0 over the JSON-RPC binding — SendMessage, GetTask, CancelTask — and accepts the
  earlier wire format: a version header that is empty or 0.3, the earlier method names, and the
  card at its earlier well-known path. A task that lasts returns its task, and the caller reads it
  again with GetTask; there is no streaming and no push notification in version 1. The same
  tokens, limits, log, metering and pause apply as to every call. Outbound, the gateway signs in
  as the card of the receiver asks — OAuth 2.0 client credentials, OAuth 2.0 authorization code
  with a stored refresh token, or an API key in a header — with a secret that lives in the secret
  store. What a card or a result says is data, never an instruction.
- Events: an agent receives them by a signed webhook it registered, or reads them with
  `get_events` and a cursor. Ontaix events do not use the `subscriptions/listen` stream that the
  revision defines for list changes, so the gateway keeps no long-lived connection.
- The gateway implements `server/discover`, which that revision requires of every server.
- Deny by default; every refusal has a machine-readable reason.
- Metering per call into `agent_usage`; budgets enforced at call time.
- Native agents use the same gateway and tools as external ones. There is no private path. A
  native agent holds no secret: for each run, the worker asks the authorization server for a run
  token, with its own workload identity and the run's identifier. The authorization server issues
  it only for a run that is running, for the gateway's audience, for 15 minutes, carrying
  organization, agent, contract version and run; for a run started by a task, it carries both
  contracts, and the gateway applies their common part (section 6.6c). The worker asks again while
  the run lasts.

## 10. Jobs, events and durability

- Jobs live in PostgreSQL. A worker claims a job with `FOR UPDATE SKIP LOCKED`, takes a lease
  with an epoch, renews it, and writes only while it holds the lease (fencing), as v1's extraction
  runner does. A job whose worker dies is resumed.
- Every job and every mutating API call from agents has an idempotency key.
- Status changes write an outbox row in the same transaction; the outbox feeds the WebSocket
  (carried), notifications and the gateway event stream. Its readers read it from PostgreSQL in
  sequence order, woken by `LISTEN`/`NOTIFY`; there is no message broker (D-022).
- Schedules are rows; one scheduler holds an advisory lock.
- A job is a list of named steps. The result of each completed step is stored with the job
  (`job_step`); a resumed job starts at the first step that has no result. A model call or an
  action is always a step of its own, so it is never repeated.
- `packages/jobs` hides the mechanism behind three calls — enqueue, step, schedule — so that a
  durable-execution library can replace it later without touching the callers.

## 11. Security

- **Identity**: local accounts (carried: Argon2id, throttling, server-side sessions that end at
  the idle and absolute limits of the organization), Forgot password by a one-time link, single
  sign-on by OpenID Connect per organization, two-step verification by time-based codes,
  provisioning of users and groups by SCIM 2.0 (wave 7). Agents: pre-registered clients of the
  authorization server; tokens bound to the gateway.
- **Authorisation**: native groups, roles and scopes (organization, workspace, ontology, domain
  product); one permission function used by every module; row filters enforced in the data plane.
  Three sources of access, and no other: a role on a scope; an approved connection, which lets an
  item read what it is connected to; a published app, which gives its audience read access to the
  Live releases the app is connected to, inside the app only. This is why a connection needs the
  approval of the owner of what is connected to. Knowledge material is readable only with a role
  on its workspace; an evidence excerpt travels with the proposal it supports. A folder gives no
  access.
- **Tenancy**: `tenant_id` and row-level security on every table (carried); database roles with
  least privilege (carried); one engine store and one set of Trino catalogs per organization.
- **Secrets**: only in the secret store; the application holds references. Data source credentials are
  mounted only in the data plane zone; the service accounts of action targets and the Git access
  tokens only in the worker. A definition never holds a secret (FR-WSP-20).
- **Audit**: append-only (carried) and hash-chained: each entry stores the hash of the previous
  entry of its organization and its own SHA-256 over a canonical form: the JSON Canonicalization
  Scheme (RFC 8785) of a fixed list of its fields, the previous hash among them. After a retention
  purge the chain verifies from its anchor, the first entry kept (FR-AUD-03). A job verifies the
  chain daily; an API verifies on demand. Every entry names its actor and, where someone else's
  rights applied, its subject. Entries hold identifiers, never personal data, so that erasing a
  person never breaks the chain.
- **Agentic risks**: the threat model of the gateway and of the agents answers each risk of the
  OWASP Top 10 for Agentic Applications (2026 edition) with a control and a test, kept in
  `docs/security/threat-model.md`. The main controls are the contract (what an agent may read and
  do), the approval for every action that is not free, the policy engine on every call, budgets,
  pause, and the rule that content is data.
- **The write path**: a change to a client system is made only by the run of an action
  (NFR-SEC-09). The target has its own address and its own service account, with the smallest
  permission that serves the action; it is never the account of a data source. The payload is
  built by the platform from the action's definition; no text written by a language model enters
  it. One record per run, an idempotency key on every call, conditions checked at the request and
  again before the run, approval by default. The threat model covers a forged approval, a replayed
  request, a target that answers twice and a target that is not the one registered. Egress to
  targets and to the Git server leaves from the worker, through an allow-list per organization.
- **Untrusted content**: text from documents, transcripts, database values and agents is data. It
  is never concatenated into instructions without delimiting, and it never changes what a tool may
  do: permissions are checked by the policy engine on every call.
- **Uploads**: type from bytes, size limits, malware scan, encrypted storage, retention.
- **Supply chain**: pinned dependencies, licence check, dependency and secret scanning, signed
  container images.
- **Web**: CSRF protection (carried), strict content security policy, secure cookies — only those of
  the session and of security (NFR-PRV-06) — and rate limits.
- **Mail**: sent from the operator's domain, which publishes SPF, DKIM and DMARC.

## 12. Client data and language models

- Default: no client row is stored. Stored: model, evidence text from capture, aggregates, business
  keys of rule matches, metric values, query hashes.
- The organization's data policy decides whether sample rows may be shown, kept as evidence, or
  sent to a language model. Default: shown masked, not kept, not sent.
- Language-model purposes: capture, digest, drafting of the structure of rules, metrics and
  processes, selection for Ask, mapping in discovery, drafting of queries, agent planning, wording
  of recommendations. Each purpose declares the data categories it may send; the adapter enforces
  it.
- Each purpose also declares its tier: reasoning (drafting, selection, agent planning), fast
  (classification, rewriting a follow-up question) or embedding (the retrieval index). One
  embedding model serves indexing and questions; changing it re-indexes.
- The adapter chooses the deployment from the purpose and the data zone of the organization. The
  model that serves a zone is not fixed in code: v1's capture model runs today on a global
  deployment only (v1 decision 124), so trial T-006 measures, on the v1 gold sets, the deployments
  that can guarantee the EU data zone.
- Native agents run on a typed agent library (Pydantic AI, MIT licence) that calls the gateway
  over MCP like any outside agent; its model calls pass through the same adapter. Single-shot
  drafting keeps the clients carried from v1.
- Deployments that receive client content process data in the EU data zone. The global deployment
  chosen in v1 (decision 124) is not used for client organizations unless their policy accepts it.
- Prompts and raw answers are not stored; their hashes, token counts and purpose are (carried).

## 13. Deployment and operations

- **Environments**: local (Compose, with the reference data), test (ephemeral in CI), dev (existing
  cluster), prod (new: separate network, database, secret store, identities). Optional showcase
  environment for presentations; it is the only place the v1 demo animation may run.
- **Azure, France Central** (carried and extended by Terraform): Kubernetes, PostgreSQL flexible
  server with point-in-time restore, container registry, key vault, storage account, NAT gateway
  with a static address, optional VPN gateway, AI Foundry model deployments, AI Speech, email
  service, monitoring.
- **Helm**: one chart for api, gateway, worker, dataplane and studio; Trino as a sub-chart; one
  engine release per organization, created by a platform job when the organization connects its
  first data source. The same chart runs on a plain Kubernetes cluster (CI proves it on a local
  one).
- **Delivery**: GitHub Actions with OIDC federation; every merge to `main` builds, tests and
  deploys to dev; prod deploys from tags after the gates; migrations are expand-migrate-contract.
- **Observability**: OpenTelemetry traces, metrics and logs; dashboards and alerts of
  NFR-OPS-01; a correlation identifier from the browser to the data source query. Spans of model and
  agent calls follow one pinned version of the conventions for generative AI.
- **Backup and recovery**: point-in-time restore of PostgreSQL; object store versioning; monthly
  restore test; runbooks.

## 14. Technology

| Area | Choice | Status |
|---|---|---|
| API, gateway, worker, data plane | Python 3.12, FastAPI, SQLAlchemy async, psycopg 3, Alembic, pydantic, uv | Carried |
| Studio | React 19, TypeScript, Vite, vitest | Carried |
| Tests | pytest, Playwright, screenshot suite | Carried |
| SQL parsing, validation and dialects | sqlglot | New |
| Compiler | Our own package on sqlglot trees | New |
| Federation | Trino, with pass-through for single-source queries | New, **Trial** |
| Engine | NVIDIA Auto Ontology behind our adapter | New, **Trial** |
| Retrieval index | pgvector in PostgreSQL | New |
| Jobs | Leases in PostgreSQL with a step journal (`packages/jobs`) | Carried, extended |
| Native agent runtime | Pydantic AI behind our model adapter | New |
| Agent protocol | Model Context Protocol, revision 2026-07-28, official Python SDK | New |
| Interchange | Apache Ossie YAML, export only | New, **Should** |
| Single sign-on, two-step verification | OpenID Connect client library, TOTP library | New |
| Telemetry | OpenTelemetry | Planned in v1, built here |
| Pictures of the editors | React Flow (`@xyflow/react`) with an automatic layout, for the process map, the contract, the definition of an action, the dataset and the data source map; the model canvas keeps the renderer of v1 | New |
| Item definitions | JSON Schema, one schema per type of item, versioned in `contracts/definitions/` | New |
| Git integration | Git over HTTPS through a library, never a shell command | New |
| Dataflows (version 1.1) | Trino writing Apache Iceberg tables to the object store, on a cluster kept for refreshes; Monaco Editor for the JSON view; Glide Data Grid for sample rows | New, wave 9 |
| Infrastructure | Terraform, Helm, GitHub Actions | Carried |

Each new dependency's licence is verified and recorded when it is added (permissive only).

## 15. Contracts to produce in wave 0

- `contracts/openapi.yaml`: new resource groups — workspaces, folders, items, connections, the
  recycle bin, knowledge (files, sessions, statements, outcomes), ontologies, concept references,
  deprecations, data sources, discovery, bindings, checks, drift, lineage, scopes, restricted
  properties, datasets, item definitions (export, import), rules, metrics, states and transitions,
  processes, releases, questions, flags, records, answer tests, demand, apps (content, audience,
  versions, usage), access requests, agents, reviews of agents, personal agents and requests for
  an agent, contracts, triggers, runs, actions (targets, requests, runs), approvals, channels, the
  Git link of a workspace, recommendations, ledger, evidence packs, value report, target
  questions, policies, single sign-on, two-step verification, users and groups by SCIM 2.0,
  conformance (verdicts, gaps, resolutions, report), agent cards and tasks between agents, erasure
  of a person. Every path carries its version (NFR-PRT-03). v1 paths for companies, document
  imports, connectors, data sources, bindings, agents and cost are revised, not reused blindly.
- `contracts/schema.sql`: section 5.
- `contracts/events.yaml`: workspace, folder, item (deleted, restored, purged), connection, knowledge
  file, digest, data source, discovery, binding, drift, rule run, metric, deprecation, release,
  question, app, access request, state change, trigger, agent run, agent review, personal agent,
  action request, action run, approval, Git sync, recommendation,
  ledger, user and group by SCIM, erasure, job.
- `contracts/mcp-tools.yaml`: section 9.
- `contracts/a2a.yaml`: section 9 — the operations served, the two wire formats, the two shapes
  of the agent card, the states of a task and how each maps to a run. Wave 0 fixes its shape with
  trial T-004; wave 5 builds it.
- `contracts/definitions/`: the JSON Schema of the definition of each type of item, with its
  version (FR-WSP-20). Ontology and dataset in wave 0; the others in the wave that builds them.
- ADRs: workspaces, folders, items and connections; the parent tree of concepts without a company
  root; the home of a concept and reuse across ontologies;
  knowledge and its digest; apps and the access they give; personal agents as stored recipes; data
  plane and Trino; engine adapter and trial; release model; policy engine; jobs; agent identity;
  approvals; recommendations and strength; audit chain, with actor and subject; client data policy;
  restricted properties and the scope fingerprint of stored results; the recycle bin; item
  definitions and their schemas; states, the state log and triggers; actions and the write path;
  the Git integration; the digest in its fixed order, the checks behind a confidence and the
  conformance job; tasks between agents and the effective access; the agent card and its store;
  deprecation; versions of published interfaces; erasure by opaque
  identifiers; layout system (with the UX
  designer); the compiler and the grammar of a selection; the four steps of Ask; query routing and
  the plan check; the retrieval index; model adapter, tiers and zones; the step journal of jobs.
