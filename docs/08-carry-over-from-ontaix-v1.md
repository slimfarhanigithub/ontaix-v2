# Ontaix V2 — What comes from Ontaix v1, Apollo and the engine

## 1. Ontaix v1

Origin: `C:\Users\Slim\source\Ontaix`, commit `3c819e004bc69799d80768b271792eedf8c34aff`
(2026-11-10). The v1 folder is read-only for this project: nothing is written, moved or deleted
there.

### 1.1 What v1 already does (and V2 keeps)

| Area | State in v1 | In V2 |
|---|---|---|
| Capture by sentence, voice, document, ontology file | Working, with evaluations | Kept. Sentences, voice and ontology files stay direct; documents now enter through knowledge items, with transcripts and recordings |
| Companies: one model per company, links between companies | Working | Become ontologies inside workspaces; several per organization; a concept has one home. The company itself is removed as a principle: no company object, no company cell, concepts are created directly (D-080) |
| Proposals and approval (single, second, branch, bulk), domains, properties | Working | Kept; extended to new element types |
| Versions of domain products | Revisions exist | Kept; the release gate is new |
| Export (OWL, SKOS, Turtle, RDF/XML, JSON-LD, Word) | Working | Kept |
| Organizations, sign-in, sessions, super admin portal | Working | Kept; the portal is named the operator's portal; single sign-on and two-step verification added |
| Audit log, append-only | Working | Kept; hash chain added |
| Language-model cost and caps | Working | Kept; agent cost added |
| Studio: canvas, proposal bar, changes, admin pages, three languages, phone layout | Working | Kept in look and behaviour, in English only (D-131): the French and German texts of v1 are not carried; moved into the layout system. The place of each function is the table of UX specification section 13.1 |
| Design system and tokens | Working | Kept unchanged |
| Infrastructure: Terraform (Azure), Helm chart, pipelines | Working for dev | Kept; production added |
| Data sources, connectors, bindings, coverage, lineage, agents registry | API contract only; removed from the app on 2026-10-11 | Rebuilt from the V2 requirements |
| Agent gateway | Health check only | Built |
| Connector package | Interface and its read-only test | Kept as the fallback path |

### 1.2 How to carry over (wave 0, step by step)

1. Copy the v1 working tree into this folder, excluding: `.git/`, `node_modules/`, any `.venv/`,
   caches (`.pytest_cache`, `.ruff_cache`, `__pycache__`), any `.env` file, what a coding tool
   keeps for itself, `infra/terraform/**/.terraform/`, `infra/scripts/ontaix-ci.env`, test
   outputs. `apps/api/tests/private/` may be copied locally; it stays ignored and is never
   committed.
2. Do not overwrite the files of this kit. v1's `README.md`, its rules file for coding tools and
   its `docs/prompts/` are not copied. v1's `docs/` is copied to `docs/v1/` and treated as
   history. `docs/design-system.md` is also copied to `docs/` because it remains the visual
   source of truth. Then `AGENTS.md` section 6 is applied to the carried tree, before the first
   commit: the lines of `.gitignore` and `.dockerignore` that name what a coding tool keeps for
   itself are removed, and the local exclude file and an allow-list replace them; in `docs/v1/`,
   a sentence that says a coding tool built something is reworded, and `docs/v1/ORIGIN.md` lists
   each one. The names of language models and agent platforms stay where the code, the
   infrastructure, the evaluations and `reference/` hold them. v1's history is not carried: the
   new repository starts its own.
3. Record the origin commit in `docs/v1/ORIGIN.md`.
4. Initialise a new git repository; first commit
   "chore: Ontaix V2 foundation (kit and v1 carry-over)".
5. Install and run every v1 suite (`pytest`, `vitest`, Playwright end-to-end and screenshots).
   They must pass before any change. A failure here is investigated first, not worked around.
6. Keep the v1 package and environment-variable names (`ontaix`, `ONTAIX_`).

### 1.3 What changes on arrival (wave 0)

| v1 | Change |
|---|---|
| `apps/studio/src/demo` (demo brain) | Removed from the product bundle; moved to a separate showcase build that no client environment deploys (D-010). Its screenshot scenes move with it. |
| `apps/studio/src/api/mock` | Stays for tests only; a deployed build must not contain it (checked in CI). |
| Seeds `ONTAIX_SEED=fixture` (the two seeded companies of v1) | Not carried. No build loads a seed: the product starts empty, and the tests read the reference data of `tests/reference-data/` (D-153). |
| `company` table and the Companies page | `company` is renamed `ontology` by an expand-migrate-contract migration. Each organization receives one workspace; each company becomes an ontology item in it. The Companies page becomes Workspaces (D-043). |
| Document imports | Each company's imports become one knowledge item connected to its ontology; their sentences stay as evidence. Until knowledge items exist (wave 2), documents enter through the ontology's Import page. |
| Agents registry rows | Become agent items in the first workspace. |
| Drawer, changes panel, docks, tools row, admin overlay | Rebuilt as inspector tabs, canvas toolbar, the rail and its panel, and the areas Catalog, Monitor, Governance and Admin portal (UX specification section 13). Identifiers and behaviours that survive keep their v1 contract. |
| Dormant contract parts (connectors, data sources, bindings, coverage, lineage, agents, cost by platform) | Reviewed against V2 requirements; revised, not reused blindly. |
| `docs/ui-contract.md` | Superseded where the UX specification says so; the UX designer writes the V2 contract. |
| CI identity (`ontaix-ci.env`), repository name | Regenerated for `ontaix-v2` by the bootstrap scripts. |
| Language-model deployments | Checked against D-019 before any client content is processed. |
| The company cell as the parent of the first concepts | Not replaced: a concept can have no parent, and then appears directly in its domain product (D-104). The parent tree stays for every other concept. |
| The starter vocabulary proposed for a new company | Not carried: a new ontology receives only what someone said, typed or imported (D-105). |
| The settings of the admin portal and its Appearance page | Each has its line in UX specification section 13.1: kept, replaced by the new structure, or not carried (D-105). |
| Visible name "Ontology Builder" (v1 decision 173) | Becomes "Ontaix" (D-050): one constant, emails, exports and the screenshot baselines. |

### 1.4 Lessons from v1 to respect

- The first week produced most of the code; the following weeks went to corrections found by the
  owner's own use. In V2 the UX reviewer and the end-to-end suites must find them first.
- On 2026-10-11 the owner removed every page whose server side did not work. That rule is now
  permanent.
- Capture quality improved by measuring first (evaluations), then tuning. Every language-model
  step in V2 follows the same order.

## 2. Apollo

Location for reading only: `C:\Users\Slim\Downloads\Apollo v2`. No source file is copied, ported or
translated. The documents below may be read for their lessons.

| Idea | Lesson in Apollo's own notes | Where it lands in V2 |
|---|---|---|
| Human approvals that survive restarts | `docs/invoicing-hitl-durable-resume.md`: approvals lost after a restart, with no error shown | Decisions as durable state in the system of record; exactly-once execution; proof P5 |
| A trace that tells the truth | `apollo-solution-invoicing/SDK-GAPS.md`: a trace reported zero rules evaluated while the agent had used two | The platform evaluates rules and writes the trace itself (FR-AGT-08) |
| Filters the platform pushes down | `docs/connector-query-expressiveness-problem-brief-2026-09-11.md`: the model filtered rows because the connector could not express the filter | Data plane and policy engine; no model filters rows (S2) |
| Tamper-evident audit | `docs/agent-trace-storage.md`: append-only, hash-chained audit events | FR-AUD-02 |
| Knowledge confirmed by a person | `docs/fact-store-explained.md`: an agent proposes, a person makes it trusted | Proposals and recommendations with evidence |
| Draft, publish, rollback | Apollo README, ontology version lifecycle | Releases |
| Solutions built elsewhere, registered | Apollo SDK and portal | Agents built elsewhere, through the gateway |
| Token usage and dashboards | Apollo portal widgets | Monitor › Cost, Governance › Overview |
| What is approved is a grammar, not a statement | `docs/adr/adr-018-composed-connector-query-shapes.md`: the model picks from a closed list and the platform builds the query; names by lookup, values as parameters, the security filter first | The compiler (architecture section 7a, D-055) |
| Code checks, the model explains | `docs/invoicing-rule-scoping-snapshot.md`: each rule answers applies, does not apply, not evaluated, or your call | Rules run by the platform; "not evaluated" (FR-RUL-10) |
| Start from a decision, validate on real cases | `docs/methodology/ontology-discovery-and-extraction.md`: seven phases with a gate each; decision coverage, expert approval rate, rework rate, time to a first governed decision, reuse | Target questions and coverage (FR-ASK-11); measures of health (FR-VAL-10) |
| Measure the value, not only the platform | `docs/product-strategy/metrics-and-validation.md` | The value report (FR-VAL-09) |
| Trust that is calibrated | `Agentic-Solutions-UI-UX-best-practices.md` | UX specification section 6: marks that say what to do, confidence in bands, one order of explanation, an inbox for what waits |
| One reader for what a concept is and what data it has | `docs/adr/adr-024-class-data-fields-are-served-by-connector-tools.md` | The release catalog is the one read model for Ask, apps, agents and the gateway |
| Documents nobody modelled are an on-ramp, not the destination | `docs/adr/adr-016-grounded-retrieval-onramp-vs-codified-process-ontology.md` | Knowledge feeds the model through proposals; answers quoted from raw material are Later |
| Blueprints for types of concept, checks across models | `docs/adr/adr-005-ontology-authoring-rails.md` | One home and conflicts are in v1; blueprints are Later |

Not taken from Apollo: its code and its graph database; its channel into other chat products (the
owner wants none in the app); a portal forked for each client.

## 3. NVIDIA Auto Ontology

Data source: https://github.com/NVIDIA/auto-ontology — Apache License 2.0. Facts below are from its
README as read on 2026-11-25 and again on 2026-11-26; trial T-001 verifies them by running it.

- It reads eleven SQL engines: PostgreSQL, MySQL, Databricks, Snowflake, ClickHouse, Trino, Apache
  Kyuubi, HeavyDB, DuckDB, SQLite and Google BigQuery. SQL Server is not among them, which is one
  reason for the federation layer (D-005).
- Its ingestion reads the query history of a data source and can tag the columns that hold personal
  data. V2 turns such a tag into a proposed restriction that an Administrator decides (FR-DAT-21).
- Compilation produces terms, their columns, joins confirmed against the data, and SQL attributes,
  stored in PostgreSQL with pgvector.
- It runs as several services (web and gateway, backend, ingestion, MCP) and needs four model
  roles on an OpenAI-compatible endpoint.
- Its ingestion endpoints have no authentication of their own: it must stay on a private network.
- Edits are kept across compilations, except which key each join uses.
- It imports and exports its model as Ossie YAML and exposes read-only MCP tools, among them a
  check that a model is ready and a check that a question can be answered. Ossie is Apache Ossie,
  the open format formerly called Open Semantic Interchange.
- An evaluation repository scores its answers with and without the ontology: the comparison that
  V2 keeps for after version 1 (D-090).
- Its answering agent works in a loop of three tools — retrieve, run a query, submit. It checks
  table and column names against the catalog before a query runs, checks and runs the final query
  before it submits, and reports that the question cannot be answered when it reaches its limit.
- It separates four model roles: reasoning, non-reasoning, embedding, re-ranking.
- People certify the elements they reviewed, after testing them with real questions.
- Its README now mentions role-based access, single sign-on and API tokens, but still no release
  versions and no row-level security: both are ours (releases, row filters).

How V2 uses it: one instance per organization inside the data plane zone, reading data sources
through Trino; called only through `packages/engine`; its snapshot stored with each release; its
own execution path never exposed to users or agents.

What V2 takes from it as ideas, whatever the trial decides: the draft of bindings from the catalog
and the data; the checks around a drafted query and the honest "cannot answer"; certification
with real questions (target questions, FR-ASK-11); model roles (tiers, architecture section 12);
the index of terms in PostgreSQL (the retrieval index); the open format for interchange
(FR-MET-09). Not taken: its web application, its sign-in, its chat and its own execution path.
