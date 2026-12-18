# Ontaix V2 — Product requirements

Version 1.6 of the requirements, 2026-11-25 (workspaces, knowledge, apps, folders and personal
agents added; then the results of the research of `docs/09-how-it-works-and-components.md`; then
what the first day of `docs/10-the-first-day.md` needs; then the audit of every window, decisions
D-087 to D-092, and the rule "realistic, nothing invented", decision D-093). Version 1.7,
2026-11-26: no requirement is added or removed; twenty-one are made exact, so that every function
has one place and every term one meaning (decisions D-099 to D-111). Version 1.8, 2026-11-26: an
audit against mature platforms adds nine requirements, brings one back from Later, completes ten
and moves one to Later (decisions D-112 to D-128). Version 1.9, same day: the product is in
English only (decision D-131). Version 2.0, 2026-12-03: nine types of item instead of five — data
source, dataflow, dataset, knowledge, ontology, process, agent, action, app; states, transitions
and triggers; an action writes to a client system; one definition per item, with export, import
and a Git repository; the market's words everywhere (decisions D-135 to D-154). Scope: version 1
of the product ("v1"), the first release a client uses on its production data.

Each requirement has an identifier and is testable. "Carried" means the behaviour exists in Ontaix
v1 and is carried over; its v1 contract in `docs/v1/` stays valid unless this document changes it.
Every requirement is a Must for v1 unless marked **Should** (built if its dependency is available)
or **Later** (not in v1, recorded so that v1 does not block it), or **Version 1.1** (built in wave
9, beside the pilot; it has its stories and its tests like any other requirement).

## 1. Users and roles

| Role | Who | May |
|---|---|---|
| **Owner** | The business person accountable for a domain product | Approve or reject proposals on it, register agents and review them, accept recommendations, approve releases, certify metrics, deprecate elements, approve translations. |
| **Builder** | Models the business with the owners | Capture, propose any change, connect data sources, create datasets, draft rules, metrics, processes, agent contracts and actions, run tests, send a release to Test. |
| **Governor** | Data and AI governance | Second approval on sensitive changes, resolve conflicts, approve agent permission increases, pause any agent, read everything; approve in place of the owners of an element that has none left. |
| **Member** | Business users | Open the apps published to their groups: ask, read certified metrics, work with agents, approve or reject when named approver, suggest a change. |
| **Administrator** | Runs the organization, or one workspace | Organization: workspaces, users, groups, roles, scopes, restricted properties, policies, budgets, access requests, provisioning, erasure. Workspace: its members, its sources and their credentials, the connections asked from other workspaces to its knowledge and data sources, its recycle bin. |
| **Auditor** | Read-only control | Read everything, export audit and evidence packs. Changes nothing. |
| **Agent** | An AI agent, registered | Read through the gateway within its contract, propose, request actions. An agent never writes by itself: only an action writes, in the mode its contract gives it. |

Roles are granted to groups, on a scope: the organization, a workspace, an ontology, or a domain
product. Governor and Auditor are always organization-wide. Members need no role on a workspace:
they receive apps. A person can hold several roles. The platform operator has its own portal,
the operator's portal (carried).

## 2. Product structure

One shell for everyone, with a rail of eight areas: **Home**, **Inbox**, **Workspaces**,
**Catalog**, **Apps**, **Monitor**, **Governance** and **Admin portal** (FR-WSP-25; see
`docs/03-ux-specification.md`). A person sees only the areas their roles open. A separate portal
serves the platform operator.

As in Power BI, an organization is arranged in **workspaces**, and a workspace holds **items** of
nine types, in four families. Items use each other through approved **connections**:

| Family | Item | What it is |
|---|---|---|
| Data | Data source | A read-only connection to a client system. |
| Data | Dataflow (version 1.1) | Transformation logic that runs on a schedule and stores its result. |
| Data | Dataset | The tables and columns an ontology may read: live on a data source, or loaded by a dataflow. |
| Meaning | Knowledge | What people said and wrote about the business, as statements with their evidence. |
| Meaning | Ontology | The model: concepts, properties, relationships, states, transitions, rules, metrics. |
| Work | Process | The map of the transitions between states, as designed and as observed. |
| Work | Agent | A registered AI agent or automation, under a contract. |
| Work | Action | A change in a client system, with its conditions and its approval. |
| Use | App | What a group of business users opens. |

```text
Data source ─▶ (Dataflow) ─▶ Dataset ──┐
                                       ├──▶ Ontology ──┬──▶ Process
Knowledge ─────────────────────────────┘               ├──▶ Agent ──▶ Action ──▶ client system
                                                       └──▶ App    (for people)
```

The loop the nine items close: a record is in a state; a trigger starts an agent; the agent requests
an action; a person approves; the action changes the client system; the record moves to its next
state.

Inside a workspace, folders arrange the items. A folder is only a place: it changes nothing about
access, connections or releases.

Builders work in Workspaces. Apps shows business users their apps, never workspaces or folders.
Catalog, Monitor and Governance cover the whole organization.

## 3. Scope of version 1

In scope: the complete loop — capture, model, data, rules, metrics, process, release, ask, agents,
actions, approvals, recommendations, value, governance — on the perimeter of section 7 of
`docs/00-vision.md`. Out of scope: section 7 below.

## 4. Functional requirements

### 4.0 Workspaces, items and connections (WSP)

| ID | Requirement |
|---|---|
| FR-WSP-01 | An organization holds workspaces. An Administrator of the organization creates, renames and archives a workspace and names its Administrators. |
| FR-WSP-02 | A workspace holds items of nine types: data source, dataflow, dataset, knowledge, ontology, process, agent, action, app. Version 1 has eight of them; dataflow arrives in version 1.1 (FR-DFL-01). An item belongs to exactly one workspace, and sits either at its top level or in one folder (FR-WSP-12). |
| FR-WSP-03 | On a workspace, groups receive the role Administrator or Builder. Inside an ontology, groups receive the role Owner on a domain product. Business users receive no workspace role. The workspace page opens its members: the people of its two groups (FR-WSP-15), whom an Administrator of the workspace adds or removes. |
| FR-WSP-04 | The area Workspaces opens on the workspaces the person can enter. A workspace page lists its folders first, then its items, with type, status, owner and last change. One "New" action offers the types of item, grouped by family — Data, Meaning, Work, Use — and a folder. One switch lists everything in the workspace as a single list, with the folder of each item. |
| FR-WSP-05 | A connection links two items: a dataset to its data source; an ontology to a knowledge item or to a dataset; a process, an agent or an app to an ontology; an action to the ontology of its concept; an agent to the actions it may request; an agent to the agents it may send tasks to (FR-AGT-18); an app to the actions it offers. A Builder of the item that connects requests it. The owner of the item connected to approves it: for an ontology, the Owners of the domain products concerned; for an action, its Owner; for an agent that receives tasks, its Owner; for knowledge, data sources and datasets, an Administrator of their workspace. Inside one workspace, a connection to knowledge, to a data source or to a dataset asked by a Builder of that workspace is approved at once and recorded. A connection can be asked from either of the two items (D-083). Every editor has a Connections section that lists both directions. |
| FR-WSP-06 | A connection can cross workspaces. The item connected to stays where it is; nothing is copied. Removing a connection shows its impact first. |
| FR-WSP-07 | Every item shows what it is connected to and what is connected to it. The Catalog shows this map for the whole organization, down to the people each app reaches (Connection map). |
| FR-WSP-08 | Search and the command menu find items across the workspaces the person can enter, in any folder, and show where each one is. With nothing typed, the command menu shows the items and pages the person opened last. |
| FR-WSP-09 | An archived workspace is read-only. Its Live content keeps serving the apps and agents connected to it until they are disconnected. A workspace can be deleted only when nothing is connected to its items and it holds no item outside its recycle bin. A deleted workspace does not go to a recycle bin: it is removed with its recycle bin, and the removal is audited. |
| FR-WSP-10 | **Later**: moving an item to another workspace; personal workspaces. |
| FR-WSP-11 | Each type of item has its own creation page and its own editor. Creation asks only what the item needs to exist, then opens the editor (FR-WSP-19). Everything chosen at creation can be changed later in the editor, except the type. Every editor has a Connections section and a Settings section: name, description, access, archive, delete. |
| FR-WSP-12 | A Builder creates folders in a workspace, and folders inside folders, up to five levels. A folder has a name, unique among the folders beside it. It can be renamed, and deleted only when it is empty. |
| FR-WSP-13 | An item can be created directly in a folder: "New" inside a folder creates it there, and the creation page says where and lets the Builder change it. Items and folders can be moved inside their workspace. A move changes only the place: connections, access, releases, history and the address of the item stay as they are. |
| FR-WSP-14 | A folder is only a place. It carries no role, no connection and no approval: access stays decided by the workspace. The name of an item stays unique for its type in the whole workspace, whatever its folder. Business users never see a folder. Lists in the Catalog show the folder of each item. |
| FR-WSP-15 | When a workspace is created, the product creates its two groups — administrators and builders — and puts the creator in both. When a domain product is created, the product creates its owners group and puts the creator in it. They are ordinary groups: an Administrator changes their members from the workspace page or in the Admin portal, and other groups can receive the same roles. |
| FR-WSP-16 | First steps: while an organization has no published app, the page Home shows the path to the first one — a workspace, a data source or knowledge, an ontology, a Live release, an app — each step with its status and one action. It is part of the page, never a window over it. The person can hide it, and it leaves by itself when the first app is published. |
| FR-WSP-18 | A deleted item goes to the recycle bin of its workspace for a retention period set by organization policy: 30 days by default, between 7 and 90. An item on which another item is still connected cannot be deleted; the page names what is connected to it (FR-WSP-09). While the item is in the bin nothing reads it, its own connections are suspended, and a deleted app leaves Use at once. An Administrator of the workspace restores it — with its folder, its connections as they were, its releases and its history — or deletes it for good. At the end of the period it is purged with its releases and its history, its suspended connections become removed, and the purge is audited. A deleted organization does not go to a recycle bin (FR-ADM-03). |
| FR-WSP-19 | One editor pattern for every type of item. Centre: the item drawn as what it is — the model as a canvas, a process as a map of states, an agent contract as five linked cards and an action as four, a dataset as its tables, knowledge as the transcript beside its statements — and the item is built by acting on that picture. Right: one inspector with everything about what is selected. Bottom: one bar, the same in every editor, where a person types or says the change they want; the platform drafts it and the person reviews it before anything is saved (NFR-PRV-05). Every picture has a list view that gives the same content and the same actions to the keyboard and to a screen reader. What can be read is changed at the place where it is read — on the picture, in the inspector or in the bar — and every way ends in the same proposal, with one verb, Propose (D-193). |
| FR-WSP-20 | Every item has one definition: a JSON document with a published, versioned schema. The editor, the API, export, import and the Git integration read and write that document and nothing else. A definition holds no client row, no credential and no identifier of an organization. |
| FR-WSP-21 | Export and import: a Builder exports the definition of one item, or of one domain product with the items connected to it, as a file; a Builder imports a file into a workspace, where it arrives as a draft. Bindings and connections to data are not carried: they are set again where the file is imported. Import validates the file against its schema and refuses a version it does not know, with the reason. |
| FR-WSP-22 | Git integration: an Administrator of a workspace links it to one repository — Git provider, repository, branch, folder — with an access token kept in the secret store; "Test connection" checks it before it is saved. Ontaix then commits one folder per item, holding its definition: an ontology at each release of a domain product, a dataset at each saved version, a process, an agent and an action when they go Live, an app at each publication; the first sync commits what is already Live or published. Each commit carries the name of the person who approved and the release or approval it comes from. Client rows, credentials, knowledge items and data sources are never synced. The page lists every item with its Git status — Synced, Uncommitted, Excluded — its version and the date of its last sync, and keeps a sync history. Ontaix calls the Git server; it needs no inbound connection (FR-DAT-04). "Disconnect workspace" leaves the repository as it is. Connecting, disconnecting, each sync and each failure are audited. |
| FR-WSP-23 | **Version 1.1**: changes from the repository. A commit made on the linked branch by someone else arrives in Ontaix as proposals on the items it touches, with the Git status "Update required"; the owner of each item approves or rejects them, and nothing goes Live by itself. A change that conflicts with a draft in Ontaix is shown side by side. |
| FR-WSP-24 | Export in an open standard: the ontology of a Live release is exported as OWL 2 in one Turtle file — domain products, concepts, properties, relationships, "is a", "equivalent to", labels, other names, definitions and states, with version, owner and release date. The file holds no client row, no binding and no credential, and a restricted property is absent for a person who may not read it (FR-DAT-21). Rules, metrics, bindings, processes and contracts stay in the definition of FR-WSP-20. A file exported from Ontaix can be imported again (FR-CAP-04) (D-159). |
| FR-WSP-25 | One shell for everyone: a header with the product name, search, help and the account; a rail of eight areas — Home, Inbox, Workspaces, Catalog, Apps, Monitor, Governance, Admin portal; a panel for the second level of the area; the work area; one inspector. There is no switch between interfaces. A person sees the areas their roles open, and an area they may not open is absent: a Member sees Home, Inbox and Apps; a Builder also Workspaces, Catalog and Monitor; an Owner, a Governor and an Auditor also Governance; an Administrator also Admin portal (D-156). |

### 4.1 Capture (CAP)

| ID | Requirement |
|---|---|
| FR-CAP-01 | A user types a sentence in the proposal bar and receives draft proposals for the concepts, relationships and properties it states. (Carried) |
| FR-CAP-02 | A user speaks, and drafts appear while they speak. (Carried) |
| FR-CAP-03 | A user uploads a document (PDF, DOCX, PPTX, XLSX, TXT, MD, images through OCR) to a knowledge item, where it is read as a whole. Dropping a document on an ontology's canvas creates a knowledge item, or adds to the one already connected, and connections it. (Carried, routed through knowledge) |
| FR-CAP-04 | A user imports an ontology or hierarchy file (OWL, RDF/XML, Turtle, SKOS, JSON-LD, CSV hierarchy) and receives a draft tree, without a language model. What a dropped or chosen file is — a document or an ontology file — is detected from the file, not asked first. (Carried) |
| FR-CAP-05 | A user uploads a workshop recording (MP3, M4A, WAV, MP4, WEBM; up to 3 hours and 2 GB) to a knowledge item, or records in the browser. The system produces a transcript with speakers and timestamps. |
| FR-CAP-06 | A user uploads a transcript (VTT, SRT, DOCX or TXT with speaker labels) to a knowledge item. The system reads sentences with their speaker and time. |
| FR-CAP-07 | A session in a knowledge item keeps its title, date, language and participants. A builder maps each detected speaker to a person or a role. The recording is kept until every statement from it is approved, rejected or discarded, then deleted; the organization policy can shorten this (FR-KNW-22). |
| FR-CAP-08 | Every proposal born from capture keeps its evidence: data source type, exact sentence, speaker, timestamp or page, file name. Evidence survives the deletion of the source file by a person. When a file is deleted for retention, or sentences for the erasure of a person (FR-KNW-16), the excerpts of the removed sentences leave the evidence; the evidence keeps the file name and the time and says that the excerpt was removed and why. |
| FR-CAP-09 | The system detects a conflict when a draft contradicts the approved model or another open proposal: one label with two definitions, one definition under two labels, or two relationships that cannot both hold. A conflict is a proposal of its own and needs a Governor. Until it is decided, the contested element stays out of the model; everything else can be approved and released (D-081). |
| FR-CAP-10 | The system detects probable duplicates (singular and plural, alias, synonym already in the model) and offers "same as" instead of a new concept. (Carried, extended to knowledge) |
| FR-CAP-11 | Ontaix works in English: the proposal bar, typed or spoken, the model it writes, proposals and answers. Knowledge material in another language is read, and what Ontaix writes from it is in English; each statement keeps its evidence excerpt in the original words. (Changed by D-131) |
| FR-CAP-12 | Capture learns from human decisions per ontology, silently. (Carried) |
| FR-CAP-13 | Language-model and OCR usage is capped per organization and per month. When the language-model cap is reached the model step is skipped and the user is told. A document that needs OCR beyond the cap is refused as a whole and nothing of it is stored; the user is told that the monthly OCR cap is reached. A document is never imported without its scanned pages. (Carried) |
| FR-CAP-14 | After material is read, the builder sees a summary: statements by type, conflicts, and the sentences by result — used, no fact, off topic (FR-KNW-21, FR-KNW-23). |

### 4.1a Knowledge (KNW)

| ID | Requirement |
|---|---|
| FR-KNW-01 | Knowledge is an item of a workspace: a resource that receives material about the business and prepares it for ontologies and processes. It has a Topic, a required field written by a person when the item is created (FR-KNW-23). |
| FR-KNW-02 | A Builder uploads transcripts, recordings and documents to it (FR-CAP-03, FR-CAP-05, FR-CAP-06), in any number and at any time. Each file shows its status: received, being read, read, or failed with the reason. |
| FR-KNW-03 | The system digests the material into statements. A statement holds one fact and has one of six types: concept, property, relationship, process step, rule, metric. Each statement keeps its evidence (file, sentence, speaker and time, or page) and a confidence computed by the platform (FR-KNW-18, FR-KNW-20). No agent and no app reads a statement: they read what was approved and released (D-169). |
| FR-KNW-04 | Inside one knowledge item, statements that say the same thing are merged and keep all their evidence; statements that contradict each other are marked. |
| FR-KNW-05 | The statements can be read and searched by type, file and speaker. A Builder can discard a statement or correct its wording before an ontology uses it; the original sentence stays as evidence. |
| FR-KNW-06 | An ontology connects to one knowledge item or several; a knowledge item can feed several ontologies (FR-WSP-05). |
| FR-KNW-07 | When an ontology is connected to a knowledge item, the system generates the business concepts of that ontology from the statements, as proposals: it reuses concepts that already exist, places new ones in a domain product, and applies conflict and duplicate detection (FR-CAP-09, FR-CAP-10, FR-MOD-18). Nothing enters the ontology without approval. A rule or a metric heard in knowledge is not created: when a builder writes that rule or metric, the matching statement is attached as its evidence (D-084). |
| FR-KNW-08 | When material is added to a knowledge item, every ontology connected to it receives the new proposals. A statement already approved, rejected or discarded for an ontology is not proposed to it again. |
| FR-KNW-09 | A knowledge item shows, for each ontology connected to it, what it produced: proposals by type and state, and the statements that produced nothing, with the reason. The section Summary shows what is prepared for each type of item (FR-KNW-21). |
| FR-KNW-10 | The full material of a knowledge item is readable only by the roles of its workspace. People who can see a proposal see its evidence excerpt. Retention follows the organization policy. |
| FR-KNW-11 | A knowledge item shows its material and its statements side by side: on the left the transcript exactly as received, with speakers and times, or the document with its pages; on the right the statements, by type. Selecting a statement shows the sentence it comes from, and selecting a sentence shows the statements it produced. The material is never changed. |
| FR-KNW-12 | A Builder of the workspace changes the statements by asking in the bar of the editor: reword, merge, split, delete, add. The platform answers with the change, shown before and after, marked "Drafted by AI" (NFR-PRV-05), with Apply and Cancel. Nothing is applied without Apply. A statement added this way keeps the person's own sentence as its evidence. The bar acts on this knowledge item only. |
| FR-KNW-13 | Every applied change — asked in the bar, made by hand, or caused by a file added or removed — creates a version of the statements: number, date, author and reason. Any version can be opened, and any two compared. Versions are never deleted, except what FR-KNW-16 removes. |
| FR-KNW-14 | One version is in use: by default the latest. "Use this version" on an earlier version keeps it in use until someone changes it; later versions are kept. A change the person applies creates a version and puts it in use. A version created by someone else, or by new material, while an earlier version is kept in use is not used: the item says that a newer version exists. |
| FR-KNW-15 | A connected ontology reads only the version in use. Changing the version in use never changes an ontology by itself: an open proposal whose statement is no longer there becomes superseded; an approved element stays, and its Owner is told that its evidence changed. |
| FR-KNW-16 | When a file is deleted for retention (NFR-PRV-04), its sentences are removed from every version. The erasure of a person (FR-ACC-10) removes the sentences that person spoke from every version of every file; the files they uploaded stay. A statement left without a quote leaves the next version (FR-KNW-20); what was already approved from it stays, with its evidence marked removed (FR-CAP-08). |
| FR-KNW-17 | Opening a file of the material shows it exactly as received, sentence by sentence, with speaker and time, or page and paragraph. Every sentence is accounted for: it shows its result (FR-KNW-23) and, when it is used, the statements it is the evidence of. Runs of sentences with the same result that no statement uses are folded and can be opened. A person adds a statement from any sentence (FR-KNW-12) (D-164). |
| FR-KNW-18 | Each type of statement has a fixed list of parts, and what is generated from a statement reads its parts, never its sentence. Concept: name, definition. Property: concept, name. Relationship: from, name, to. Process step: step, concept, from, to, role, trigger. Rule: applies to, condition, limit, counted from, strength. Metric: name, applies to, what is counted, over what. Each part has an origin: Said — its words are in the quote; Inferred — taken from the sentences around or from the speaker; Not said (D-165). |
| FR-KNW-19 | Never a guess. A required part that was not said, or a vague word, stays empty and raises a question that names the part. The statement is then "With a question". A question is closed by an answer saved as a statement under the name of its author, which makes a new version (FR-KNW-13), or by the builder who fills the part in the rule, the step or the concept built from the statement. An open question is listed with the gaps of the ontology (FR-MOD-27) (D-166). |
| FR-KNW-20 | Confidence is computed by the platform from four checks, each Passed or Failed and shown with the statement: the quote is found word for word in the material; every name and number of the statement is in its quotes; a second, independent reading gives the same statement; the required parts are complete. High: the four pass. Medium: one does not pass. Low: two do not pass, or the second reading did not find the statement. A statement without a quote is not kept. A statement marked High is right 97 times in 100 on the reference material (D-167). |
| FR-KNW-21 | A knowledge item has a section Summary, after Material and Statements: what is prepared for each type of item that reads the statements. Ontology: the concepts, relationships and properties. Process: the steps in order, each with its concept, from, to, role and trigger. Business logic: the rules and the metrics. Each card gives the number of statements behind it and the action that starts the item — New ontology, New process — or opens the one that exists. Nothing is created without the builder (FR-KNW-07) (D-164). |
| FR-KNW-22 | Recordings: when the material is a recording that the platform transcribed, the quote of a statement can be listened to, a fifth check, "Heard clearly", is added to FR-KNW-20 and counts in the bands like the four others (High: all pass; Medium: one does not; Low: two do not), and the names of the model and of the organization are given to the speech step as a phrase list. The recording is kept as FR-CAP-07 says (D-168). |
| FR-KNW-23 | What is read from a file is only about the Topic of its knowledge item. Each sentence is first read against the Topic, with the sentences around it, and gets one result: Used — with the types of its statements; No fact — on topic, and no statement uses it; Off topic — side talk. Statements are made from sentences on topic only: an off-topic sentence is never the evidence of a statement. The file page shows the result of every sentence, with a filter for each result and the count of each. A person who disagrees adds a statement from the sentence. Changing the Topic, in the Settings of the item, reads the material again and creates a version (D-173). |
| FR-KNW-24 | Each statement that the data can speak to has a verdict from the data, in a column Data: Confirmed, Contradicted — with its number of records — or No data. Confirmed means: for a concept, a table holds it; for a property, a column holds it; for a relationship, a join holds it; for a process step, the order is followed; for a rule and a metric, the measure can be computed. The verdicts are computed again when a release of a connected ontology goes Live, once a day, and on demand with Run check (D-160, D-163). |

### 4.2 Model and proposals (MOD)

| ID | Requirement |
|---|---|
| FR-MOD-01 | An ontology holds domain products, concepts, properties, relationships, states, transitions, rules and metrics. A relationship has a name; its types are: named relationship, "is a", "includes", "equivalent to", "conflicts with". A process is an item of its own (FR-PRO-01). (Carried, extended) |
| FR-MOD-02 | Every change to any model element is a proposal with statuses open, approved, rejected, superseded. Editing an open proposal's draft needs no new approval. When the author is an Owner of the domain product and the four-eyes policy does not ask for another person, proposing and approving are one action, recorded as both (D-088). That holds for a change the person composed and sees whole as they click: a rule or a metric on its page, an edit in the inspector, a connection, an app. What a language model, the engine or an imported file produces — the drafts of a sentence taught on the canvas, the proposals from knowledge or from an ontology file, the bindings of discovery, the suggestions of Expand, the proposals a accepted recommendation drafts — arrives as open proposals and waits for an explicit approval in Changes, even when an Owner started it (D-111). (Carried, extended to new element types) |
| FR-MOD-03 | The Owner of the domain product approves. A Governor's second approval is required for: conflicts, renaming or deleting an approved element, relationships across domain products, any increase of an agent's permissions, and changes to a rule or metric that is Live. |
| FR-MOD-04 | An organization policy "four eyes" has three values: off, sensitive (default), all. When it applies, the author of a proposal cannot give the approval the policy requires. |
| FR-MOD-05 | Approve one, approve a branch, approve all, reject one, reject all, with the cascade rules of v1. (Carried) |
| FR-MOD-06 | A concept's detail shows everything known about it in one place: definition, aliases, properties, relationships, bindings and their checks, states and transitions, rules, metrics, the processes, agents and actions that use it, lineage, history, evidence. Every section is open; a person can fold a section and the panel remembers it. For each state it shows the step that leads to it. The ⋯ menu beside the name holds every action on the concept (D-188). |
| FR-MOD-07 | Pointing at a concept on the canvas for 300 ms opens, in a card beside it, the same panel as its detail (FR-MOD-06), for reading: same sections and same rows, no menu and no action. The card never covers its concept, opens on the side with more room, stays while the pointer is on the concept or on the card, and does not open for the concept the inspector already shows (D-188). |
| FR-MOD-08 | Canvas behaviours of v1: live growth by division; focus — pointing lights the neighbourhood of a concept, a click keeps it; arrange; zoom; full screen; multi-select; a relationship made by dropping one concept on another; grow a concept from another; expand a concept with suggestions of the model, each a proposal; the lineage of a concept; move to a domain product. The canvas is drawn by the renderer of v1 (UX specification section 2.1). (Carried) |
| FR-MOD-09 | Search finds any model element by label, alias or definition. |
| FR-MOD-10 | Every approved change increments the draft version of its domain product. Full history is kept; any two versions can be compared. |
| FR-MOD-11 | Deleting or renaming an element first shows its impact: bindings, rules, metrics, processes, agents, answer tests and people affected. An ontology can be emptied the same way — every concept and relationship removed, its domain products, owners and connections kept — as one proposal with its impact (the Reset model of v1). A name is a label: the items that use the element follow the new name and the bound value does not change (D-193). (Carried, extended) |
| FR-MOD-12 | Domain products — the domains of v1 — can be created, renamed, recoloured and deleted, and concepts moved between them, each as a proposal. A domain product has one colour, among the nine categorical colours of the design system; a new one takes the first that its ontology does not use. (Carried) |
| FR-MOD-13 | There is no company object. An ontology has a name and a free description, and nothing requires it to describe a company. A concept is created directly in an ontology, in one of its domain products, with no company to create or to link first. A concept keeps the parent it was born from, as in v1, or has none; a parent is a concept defined in the same ontology, in any of its domain products, never a concept the ontology reuses by reference: nothing replaces the company cell as a root, and a concept without a parent appears directly in its domain product (D-104). The companies of v1 become ontologies: the name and the description are kept, the company cell leaves the canvas, and the links between companies become links between ontologies. Where a business has several legal entities, "Company" is an ordinary concept with data behind it. (Owner's decision D-080) |
| FR-MOD-14 | Export the approved model to OWL, SKOS, Turtle, RDF/XML, JSON-LD and Word. (Carried) |
| FR-MOD-15 | A Member can suggest a change from an app; it enters the same proposal queue with origin "suggestion". |
| FR-MOD-16 | An ontology is an item of a workspace. A Builder creates one empty, from a knowledge item or from an ontology file. Creation names the first domain product and its owners (FR-WSP-15): an ontology always has at least one domain product, so that every proposal has an owner. A new ontology holds only what someone said, typed or imported: the starter vocabulary of v1 is not carried. An organization can hold several ontologies. |
| FR-MOD-17 | A concept has one home: the ontology and domain product where it is defined. Another ontology reuses it by reference, at the Live release of its home that the reusing domain product's own release was tested with; a newer home release reaches it with the next release of the reusing domain product (S5). It can add its own relationships and bindings to it, never a second definition. A domain product that reuses a concept can go Live only when that concept is Live in its home. |
| FR-MOD-18 | When a proposal would define a concept that already has a home in the organization (same label, alias or definition), the system offers to reuse it. Keeping a separate definition is a conflict that needs a Governor. |
| FR-MOD-19 | One view shows several ontologies together, with the links between them: reuse, "equivalent to", "conflicts with". |
| FR-MOD-20 | **Later**: a library of templates. The definitions of a domain product and of the items connected to it — processes, agent contracts, actions, apps — are already exported and imported as files (FR-WSP-21); a library would offer them for installation in another organization, where they arrive as drafts. Rules and metrics hold no SQL, so only the bindings are new. A client's model enters a template only with that client's agreement. |
| FR-MOD-21 | **Later**: translations of the names, aliases and definitions of the model, if the product is ever offered in another language (D-131). |
| FR-MOD-22 | Deprecation: an Owner deprecates a concept, a property, a metric or a rule with a date and, where one exists, its replacement. Until the date it keeps working with the status Deprecated, and everyone who uses it is told: the Builders of the apps that show it, the Owners of the agents that read it, the people whose personal agents watch it, and gateway clients, by a notice in each response. A release that removes it before its date is refused while a Live app or agent still uses it; after the date the platform proposes its removal, which the Owner approves like any proposal (FR-MOD-02), and it leaves the next release. Relationships, states and transitions are not deprecated: they are retired by a proposal with its impact (FR-MOD-11). |
| FR-MOD-23 | States: a concept can have one list of states — a closed list in which a record has exactly one state at a time. Each state has a name and an order. A state list is a model element like any other: proposed, approved by the Owner of the domain product, versioned and released. |
| FR-MOD-24 | A state list is bound to data like a property (FR-DAT-08): either the values of one column are mapped to the states, or each state is derived from a timestamp that is filled. Discovery proposes a state list for a concept when a column holds few values that repeat; the proposal shows the values and how many records hold each. A value mapped to no state is counted and shown, never hidden. |
| FR-MOD-25 | Transitions and steps: a transition goes from one state to another state of the same concept; the first transition of a concept has no state before it and creates the record. A transition has an optional name, a verb — it is then called a step (Create, Approve, Send) — an optional role, which is a concept of the ontology, optional rules that must hold, an optional system, an optional trigger — a state of a related concept that starts it ("when Purchase order is Sent") — and, where the data has one, the timestamp that proves it. A transition is a model element. The transitions of a concept say what is allowed; a process shows them as its steps (FR-PRO-01). A trigger between steps describes the business: Ontaix does not run a process (FR-PRO-07) (D-190, D-191). |
| FR-MOD-26 | State history: where the data source keeps a timestamp per state or a history table, the path of a record is read there. Where it keeps only the current status, Ontaix records each change it sees in a state log: the record identifier as a hash of its key, the old state, the new state and the time it was seen — no other content of the record (NFR-PRV-01). The log starts when the state list goes Live and says so. |
| FR-MOD-27 | An ontology has a section Conformance: the gaps between what people said and what the data shows. A gap is a statement the data contradicts (FR-KNW-24), two statements in conflict, an open question of a knowledge item (FR-KNW-19), or a question from the data — a state value nobody named, a transition that is not designed, a table much used outside the model, one metric computed in two ways. Each gap has its type, its figure, its status and its owner. The Owner resolves a contradicted statement in one of three ways: the statement is right — the records are deviations and stay on the process; the statement is wrong — it is corrected by a proposal; the data is wrong — a check is added on the dataset. A question is answered — the answer becomes a statement under the name of its author — or marked not relevant. Nothing changes silently (D-160, D-163). |
| FR-MOD-28 | Pointing at a concept on the model, or at a concept or a step in the process view, shows one "+" at the top right of the element. It opens one menu: a search field, then what can be added there, by kind. On a concept: Model (Concept, Relationship, Property, State), Business logic (Rule, Metric), Automation (Agent). On a step: Process (Step before, Step after, Another path), Business logic (Rule), Automation (Action, Agent). The row under the pointer is previewed on the canvas as a proposal; the new element is linked and placed by the canvas, and it is a proposal like any other (FR-MOD-02). "Step after" asks for one word, the verb, and the state is named after it (D-194). |

### 4.3 Data (DAT)

| ID | Requirement |
|---|---|
| FR-DAT-01 | A data source is an item of a workspace. An Administrator of the organization or of the workspace registers it: type, host, port, database, schemas in scope, credentials. Credentials go to the secret store; the application keeps a reference only. |
| FR-DAT-02 | A data source type is a configuration of the one query engine (architecture section 8), not a code path of its own. Types in v1: PostgreSQL, Microsoft SQL Server and Azure SQL, MySQL, files (CSV, Parquet) read in place from a storage container or a file share of the client, which Ontaix never copies. **Should**: the SQL analytics endpoint of a Microsoft Fabric warehouse or lakehouse, Databricks SQL, Snowflake and BigQuery, each when a test account exists by week 5. Ontaix has no connector to a business application of its own: it reads the client's databases and data platform, where those applications already land. |
| FR-DAT-03 | "Test connection" reports reachability, authentication, the visible schemas, and whether the account holds any write privilege. A write privilege is shown as a warning that the Administrator must acknowledge. |
| FR-DAT-04 | Connectivity: TLS to a public endpoint from a fixed outbound address the client can allow, or a private link (VPN or private endpoint) per organization. Ontaix never needs an inbound connection to the client. |
| FR-DAT-05 | Protection of the client system, per data source: statement timeout, row limit, maximum concurrent queries, allowed time windows, daily query budget, optional read replica address, and a Pause control that cancels and blocks all queries at once. |
| FR-DAT-06 | Discovery on a dataset, for an ontology connected to it, proposes bindings: concept to table or view, property to column, relationship to join, and candidate new concepts, each with confidence and evidence. It also proposes state lists (FR-MOD-24). In version 1 a concept is bound to one table or view of one dataset (D-086, D-143). |
| FR-DAT-07 | For every proposed and approved binding the system computes and stores checks as aggregates: row count, fill rate, key uniqueness, join orphan rate, freshness, type compatibility. Thresholds are set per organization and can be overridden per binding. |
| FR-DAT-08 | A binding is a proposal the Owner approves. Approved bindings belong to the draft and are pinned in releases, including the exact join. |
| FR-DAT-09 | Coverage is computed per concept, property and domain product: bound, partly bound, no data behind it. |
| FR-DAT-10 | Lineage shows the path from end to end: on the left the statements people made and the columns of the dataset; then the property, the concept, its states and transitions, the rules and the metrics; on the right the step of the process, the action, the agent and the app that use the element, the people who approve and the system an action writes to — with the people and agents that used them in the chosen period (D-162). |
| FR-DAT-11 | Schema drift: the system compares the data source schema on a schedule. A change that touches a binding creates a drift event; a breaking change (column or table gone, type changed, key no longer unique) opens a proposal, blocks any release that depends on it, and marks dependent Live items "at risk". |
| FR-DAT-12 | Freshness is monitored per binding against a threshold; a stale binding marks dependent answers and metrics "data may be late" with the time of the last row. |
| FR-DAT-13 | Row-level security: an Administrator defines, for a concept, which property values a group may see. The policy engine enforces the scope in every query by rewriting it. |
| FR-DAT-14 | Data policy per organization: show sample rows (off, masked, on), store sample rows as evidence (off by default, with retention), send rows to a language model (off by default), send column names and profiles to a language model (on by default). |
| FR-DAT-15 | Second connection mode: an existing ontology is imported from a file and its elements are mapped to Ontaix concepts as equivalences; the import can be repeated and shows what changed. Live connectors to ontology products are **Later**. |
| FR-DAT-16 | **Should**: where the data source keeps a query history, the system reads it to suggest metrics and to detect the same metric computed in different ways, shown as a conflict with the size of the gap. |
| FR-DAT-17 | Removing a data source shows its impact first and, once approved, removes its bindings and marks dependent elements "no data behind it". |
| FR-DAT-18 | Before a query runs, the data plane asks for its plan. A query on one data source is sent whole to that data source, in its own SQL dialect, so that the data source does the work and only the result travels. A query across data sources runs in the federation layer only when the plan shows its filters applied at each data source and the rows to move within the limit; otherwise it is refused with its reason (S6). The plan is logged with the query. |
| FR-DAT-19 | The semantic model of a BI tool is a type of data source. Its measures arrive in Business logic as proposals, each with the report it is read from and its definition in the tool, compared with the model: the same as a metric — it is linked to it; in conflict with a rule or a metric — with the figures of both; or new — a Builder writes the metric from it and an Owner certifies it. Version 1 reads the semantic models of Power BI (D-161). |
| FR-DAT-20 | **Later**, for live datasets: properties of one concept taken from a second data source. In version 1.1 a dataflow joins two data sources into one table and removes the need (FR-DFL-06). The first data source says which records exist and gives the key; the other data source adds properties, joined on that key or through a mapping table of the client; each property comes from one data source only; the binding shows the share of records found on both sides. |
| FR-DAT-21 | Restricted properties: an Administrator marks a property as personal data or as confidential and names the groups that may read it; each change is audited and shown to the Owner of its domain product. For anyone else the property does not exist: it is absent from the model of an app, from answers, records, exports, stored results, the retrieval index, gateway results and the messages of personal agents, and a metric or a rule that uses it is protected the same way. Discovery proposes the mark for columns that look like personal data, found by their names and by patterns checked in the data plane, and the profile of such a column is withheld from language models until the Administrator decides. The values and the profile of a restricted property never reach a language model. |
| FR-DAT-22 | An ontology can be started from a dataset (New ontology, Start from: Dataset): discovery proposes the concepts, their properties, the relationships and the state lists it finds in the tables (FR-DAT-06, FR-MOD-24), named with the words of the system. Data gives structure and figures; it gives no definition, no reason and no role: those come from people. Everything from data is a proposal that an Owner approves, and a rule is never guessed from patterns (D-161). |

### 4.3a Datasets (DST)

| ID | Requirement |
|---|---|
| FR-DST-01 | A dataset is an item of a workspace: a named selection of tables, views and columns of one data source, with no transformation. It has an owner group and a description. |
| FR-DST-02 | The first dataset of a data source is created in the Scope step of its creation, from the tables and columns chosen there: it adds no step. A Builder creates other datasets on the same data source later, for another team or another perimeter. |
| FR-DST-03 | A live dataset stores no row. A query on it is sent to its data source under the rules of FR-DAT-18 and within the limits of FR-DAT-05. |
| FR-DST-04 | An ontology reads data through datasets only: bindings (FR-DAT-08) name a table and columns of a dataset, never of a data source. A dataset can feed several ontologies. Discovery, checks, drift and freshness (FR-DAT-06, FR-DAT-07, FR-DAT-11, FR-DAT-12) apply to the tables of a dataset. |
| FR-DST-05 | Every saved change to a dataset creates a version; any version can be opened, compared and restored. Removing a table or a column that a binding uses shows the impact first and, once confirmed, is handled as a breaking change of FR-DAT-11. |
| FR-DST-06 | Restricted properties (FR-DAT-21) and row-level security (FR-DAT-13) are defined on concepts and properties, and apply to every query whatever dataset it reads. The dataset editor shows, for each column, the property bound to it and whether it is restricted. |
| FR-DST-07 | **Version 1.1**: a dataset can be loaded by a dataflow instead of being live. Its tables are then the output tables of the dataflow (FR-DFL-04). A dataset moves from live to loaded, or back, without any change to the bindings that use it. |

### 4.3b Dataflows (DFL) — version 1.1

| ID | Requirement |
|---|---|
| FR-DFL-01 | **Version 1.1**: a dataflow is an item of a workspace. Its definition (FR-WSP-20) holds its inputs — tables of data sources or of other dataflows —, an ordered list of transformations, its output tables and its schedule. Transformations in the first release: select columns, filter rows, join, derived column, aggregate, union. Expressions use the language of rules and metrics. |
| FR-DFL-02 | **Version 1.1**: the dataflow editor has three linked zones — the flow from inputs to outputs, arranged by the platform; the steps of the selected box, in plain words; sample rows with a profile above each column, refreshed at each step within the limits of FR-DAT-05 — and a JSON view of the same definition, validated as it is typed. Where the data policy does not allow sample rows (FR-DAT-14), the editor shows profiles only. |
| FR-DFL-03 | **Version 1.1**: a dataflow is refreshed on its schedule, inside the time windows of each data source, as a durable job (NFR-REL-03). A refresh is complete: the new tables replace the old ones in one step, and a failed refresh leaves the previous tables in place. Each refresh records its duration, its row counts and its result. |
| FR-DFL-04 | **Version 1.1**: the output of a dataflow is stored as Apache Iceberg tables in the object store, in an area of its own per organization, which the client's data platform can read. Storing rows is allowed per organization in the data policy (FR-DAT-14) and is off by default; the data map, retention and erasure cover these tables (NFR-PRV-03, NFR-PRV-04, FR-ACC-10). |
| FR-DFL-05 | **Version 1.1**: a dataflow holds no free SQL: the compiler writes the query of each refresh from the definition. The lineage of every output column to its input columns is exact, so that restricted properties and row-level security apply to stored tables as to live ones. |
| FR-DFL-06 | **Version 1.1**: a dataflow can join tables of several data sources. |
| FR-DFL-07 | **Version 1.1**: quotas per organization: number of dataflows, stored size, refreshes per day. A quota that is reached refuses the refresh and tells the owner. |
| FR-DFL-08 | **Version 1.1**: every saved change to a dataflow creates a version; any version can be opened, compared and restored. Datasets and bindings that an output table feeds are shown before a change that removes it. |

### 4.4 Rules (RUL)

| ID | Requirement |
|---|---|
| FR-RUL-01 | A builder writes a rule as a sentence. The system drafts a structured rule: scope concept, condition on properties with operators from a closed set, parameters — a property of the scope concept or of a concept reached by a relationship is compared with a value, with another property, that property scaled by a percentage or shifted by a number of days or of working days (Monday to Friday, no holiday calendar in version 1), or with the time a record has spent in its state; a condition can also ask that a related record exists or does not —, severity — Information, Warning or Critical, which orders the results in Monitor and travels with each event, and changes nothing in how the rule runs — and owner. The platform compiles the query from this structure and the catalog (architecture section 7a), and shows how many records match today and how many it cannot evaluate. |
| FR-RUL-02 | A rule cannot be proposed without at least two test cases: one that must match and one that must not. Test cases are chosen from real rows by key or written as values. |
| FR-RUL-03 | The Owner approves the rule seeing the sentence, the structured form, the query, the count and the test results. |
| FR-RUL-04 | A Live rule runs on a schedule and on demand. Each run stores the count, the keys of matching records, the count of records it could not evaluate with the property that was missing, the query hash, the release and the duration. Rows are not stored. |
| FR-RUL-05 | A rule has versions. Changing a Live rule is a proposal that shows the difference in matching rows between the two versions on current data. |
| FR-RUL-06 | When a run finds new matching records the system emits an event that can start agents and notifications. |
| FR-RUL-07 | Results can be viewed as a trend and broken down by any bound property of the scope concept. |
| FR-RUL-08 | What-if: a user changes a parameter of a rule and sees, on a chosen past period, how many records would have matched and how the count differs. Nothing is changed. |
| FR-RUL-09 | No language model takes part in running a rule, nor in writing its query (S2): the query is compiled by the platform from the approved structure and rebuilt at each release. |
| FR-RUL-10 | A rule has three outcomes for a record: matches, does not match, not evaluated — a value the condition needs is missing. "Not evaluated" is counted and shown beside the matches, by missing property. It is never folded into "does not match" (S6). |

### 4.5 Metrics (MET)

| ID | Requirement |
|---|---|
| FR-MET-01 | A builder defines a metric from a sentence. The system drafts name, definition, unit and the formula as a structure: measure and aggregation — a count, a sum or an average of a property, the difference in days between two dates, a share of records that meet a condition, or the ratio of two such measures —, filters, time grain, allowed dimensions. The platform compiles the query from this structure and shows the value today, with the count of records excluded because a value is missing. |
| FR-MET-02 | A metric needs at least one test (a period and dimension values with an expected value or bounds) before it is proposed. |
| FR-MET-03 | The Owner certifies the metric. A certified metric is served to apps (Ask and Metrics), personal agents, the gateway and exports. |
| FR-MET-04 | One definition: for the same parameters, release and data state, every consumer receives the same value. This is tested (proof P4). |
| FR-MET-05 | The system detects competing definitions (same name, alias or the same measure on the same concept with different filters) and raises a conflict. |
| FR-MET-06 | Export: CSV of a metric by dimension and period, and the generated SQL text of the definition for the client's own tools. Ontaix never creates objects in the client database. |
| FR-MET-07 | **Should**: a target and alert thresholds per metric, held in its version and set by a proposal. The platform checks them when the stored value is refreshed, at least once a day, and notifies the owner group once when a threshold is crossed. |
| FR-MET-08 | A certified metric whose value for the asked parameters is already stored and still current is served from the stored result, with its data time; no query reaches the data source. A stored value is current until the metric's refresh interval ends (a setting, one hour by default) or its bindings report newer data. A stored value belongs to the row filter and the restricted properties it was computed under: it is served only to a caller whose access gives the same fingerprint. Stored or computed, the value is the same (FR-MET-04). |
| FR-MET-09 | **Later**: export of the certified metrics of a Live release, with their dimensions and the relationships they use, in the Apache Ossie format, once the format publishes a release (A-035, D-123). |

### 4.6 Process (PRO)

| ID | Requirement |
|---|---|
| FR-PRO-01 | A process is an item of a workspace: name, description and a process owner. It is the map of the transitions (FR-MOD-25) between the states of one concept, or of several concepts linked by relationships, in the ontologies it is connected to. A step of a process is a transition with its name (FR-MOD-25): its role, its rules, its system, its trigger. |
| FR-PRO-02 | A process is created empty and drawn by hand, from a sentence that states a sequence, from the statements of a knowledge item, or from the data: the transitions observed in the records of a concept over a chosen period, where a transition is proposed when at least 5% of the records follow it (a setting: 1%, 5% or 10%) (D-161). It is Draft until it is submitted for approval; approved by its process owner, it is Live. A state or a transition that the ontology does not hold yet is proposed to the Owner of its domain product. |
| FR-PRO-03 | Observed: for a chosen period, the process is measured at the data source — the number of records in each state, and for each transition the number of records and the median duration — from the state history of FR-MOD-26. |
| FR-PRO-04 | The process view has two modes, Designed and Observed. Observed shows one kind of figure at a time, always with its unit: by default the records in each state, which add up to the records of the concept; the Metric control changes it to the records of each step in the period or to its median duration. Above the view: Records in period — the records that started in the process in the period — Conformance (the share of those that followed only designed transitions) and Median duration. A deviation — skipped state, rework (a return to an earlier state), a transition that is not designed — is drawn as a dashed bracket with its name and its records, and listed in the inspector of the process with its share and "View records" (D-192). |
| FR-PRO-05 | A concept, a state or a transition without data is shown as "No data": the line of the concept is dimmed, its states and steps carry no figure, and it is excluded from every measure. |
| FR-PRO-06 | The process view shows, under a step, the action that performs it (FR-ACT-01), the rules that must hold and the agent that a trigger starts on the state before it (FR-AGT-16), with when it asks. "New agent" from a state, or from the "+" of a step (FR-MOD-28), opens the creation of an agent with that trigger. An ontology shows, on a concept, the processes that use it, and shows a process on its model (FR-PRO-09). |
| FR-PRO-07 | **Later**: running a process — Ontaix describes and measures a process in version 1; it does not orchestrate it. |
| FR-PRO-08 | A process editor has three sections: Map, Connections, Settings. The canvas toolbar of the Map holds, in this order: the list of the processes connected to the same ontology, each with its status and a check, then All processes and New process; Designed or Observed; Period; Metric; the zoom; the switch of FR-PRO-10. Choosing another process keeps the mode and the period (D-195). |
| FR-PRO-09 | A process is shown on the model of its ontology: Show lists the processes, each with a check. Nothing moves and every concept stays; a concept in no shown process is dim. A concept that a shown process follows carries its life — its states in order, the last one filled — with the name and the status of the process; a proposed life is dashed. A concept that does steps says them under its name. A trigger is written on the relationship it follows. Steps, actions, rules and agents are not drawn on the model. The inspector lists the processes shown, their concepts, roles and triggers (D-157). |
| FR-PRO-10 | One switch, Model \| Process, changes between the model with a process shown and the process view. It is the last control of the canvas toolbar on both, and it is one canvas: what is not the selected process leaves, each concept of the process goes to its place with the same shape and the same size, and each line grows in the order of the process. The process, the selection and the inspector do not change. Each view has its own address, and Back returns to the other. The motion lasts 1.3 seconds; with the Animations switch of the organization off (FR-ADM-01) or the device setting "reduce motion", the change is immediate (D-158, D-172). |
| FR-PRO-11 | The process view is read from left to right. Each concept the process follows stands at the start of its own line and its life runs to the right; a concept that a trigger starts has a dotted line from its cell to its first step, placed after the state that starts it. Only the concepts of the selected processes are drawn, each once: a concept that does steps stands above the line, over the steps it does, with one link to each. One shape for each kind, and only a concept is a sphere: state, a milestone on the line, the last one filled; step, a pill on its arrow with its verb; action, a filled tile; rule, a shield; agent, a four-point star; trigger, a tag with a bolt on a grey curve; deviation, a dashed red bracket. Under a step, by name: its action, its rules, its agent and when it asks. Under a state: its name and its figure. A key names the shapes present. What is Draft or proposed is dashed. A selected step is changed in a form: Name, Role, Action, Rules, Trigger (D-189, D-193). |
| FR-PRO-12 | Several processes can be shown at once, in the process view and on the model; the toolbar says how many. In the process view each process keeps its lines, a Draft is dashed, a concept that does steps in two processes is drawn once between their lines, and a trigger between two processes goes from a state on one line to a step on another. Choosing another process moves the concepts the two share to their new place (D-195). |

### 4.7 Release (REL)

| ID | Requirement |
|---|---|
| FR-REL-01 | Each domain product has three stages of content: Draft (working), Test (candidate), Live (served). |
| FR-REL-02 | Sending to Test freezes an immutable snapshot: concepts, relationships, properties, bindings, rules, metrics, processes and the agent contracts that depend on the domain product, so that the checks test them. A process, an agent contract or an action keeps its own status and goes Live by its own approval; it reads the Live release of the domain products it uses. A candidate can be withdrawn while it is in Test: the domain product goes back to its draft, and the candidate stays in the history with the status Retired and no Live date. |
| FR-REL-03 | Checks run on the candidate: bindings within thresholds; no breaking drift; rule tests; metric tests; answer tests; agent replays; no open conflict touches an element of the candidate; every reused concept Live in its home. Each check has a result, a time and its evidence. |
| FR-REL-04 | The candidate lists its impact: metrics, rules, agents, personal agents, answer tests, apps and their audiences, the ontologies that reuse its concepts, and the groups affected by each change. |
| FR-REL-05 | Going Live needs the Owner, and a Governor when the release holds a sensitive change (FR-MOD-03). A failed check blocks Live; it cannot be overridden. |
| FR-REL-06 | Going Live is atomic. People and agents read only the Live release, resolved by its identifier (S3). |
| FR-REL-07 | The previous release is kept. Rollback is one action by an Owner or a Governor, audited, and takes effect on the next read. |
| FR-REL-08 | Release notes are generated in business words: what was added, changed and removed, and which conflicts stay open and are therefore not in the release. |
| FR-REL-09 | Live releases are re-checked on a schedule (drift, freshness, tests). A failure marks the release "at risk" and notifies its Owner. |
| FR-REL-10 | Any two releases can be compared. |

### 4.8 Ask (ASK)

| ID | Requirement |
|---|---|
| FR-ASK-01 | A Member asks a question inside an app, in English. The scope is the Live releases of the app's ontologies that the person may read. |
| FR-ASK-02 | Resolution order: (1) a certified metric or rule that matches the question; (2) a selection — concepts, properties, filters, grouping, measure — that the platform compiles into a query from approved bindings and joins; (3) where the app allows it, a query drafted by the engine, checked against the release (tables, columns and joins must be approved ones) and corrected at most three times; (4) a refusal. A language model writes query text in step 3 only. |
| FR-ASK-03 | Every answer shows its result, the definitions it used, the query, the release, the freshness of the data and one mark: **Certified** (a person approved the definition) or **Generated** (built for this question from approved elements). For a Generated answer the inspector says how it was built: compiled by the platform, or drafted and checked. |
| FR-ASK-04 | A refusal names the reason in business words — no data behind a concept, outside the person's scope, an ambiguous term with its candidates — and offers the next step. An unanswerable question is recorded in the demand list. |
| FR-ASK-05 | "This is wrong", with a reason, sends a flag to the Owner. A flag keeps the question, the reason, the mark, the release and the hash of the query, never rows; the Owner sees the answer computed again with the Owner's own rights. Resolving a flag can create an answer test, a proposal, or both. The asker is told the outcome. |
| FR-ASK-06 | An answer test is a saved question with an expected result or assertion. Answer tests run at every release (FR-REL-03). |
| FR-ASK-07 | Follow-up questions keep the context of the conversation. Nothing is shared between users. After an answer, Ask offers at most two next questions taken from the release, not written by a language model: the same result split by a dimension the metric allows, and a certified metric or rule on the same concept. |
| FR-ASK-08 | Row filter and permissions apply to every answer. Every question is logged: who, when, release, query hash, mark, duration. |
| FR-ASK-09 | **Later**: in an ontology, the Test page runs a set of questions with the model and without it, and shows both results side by side with a score (D-090). The proof P2 of the test plan measures this for the product itself. |
| FR-ASK-10 | Results can be shown as a table, a single value or a simple chart, and exported to CSV within the row limit. |
| FR-ASK-11 | Target questions: a Builder lists the questions an ontology must answer, at creation or later. Each becomes an answer test (FR-ASK-06). A target question starts without an expected answer: in Test and release a Builder runs it, checks the answer and saves the result or an assertion as expected; until then it counts as not answered. Coverage — the share of target questions answered with the mark Certified — is shown on the ontology, on the apps connected to it and in Governance › Value. |
| FR-ASK-12 | "How this was worked out" follows one order for every answer, metric and rule result: what was counted (definitions, filters, period, the person's scope); how, in plain words; where the data comes from and its time; what to keep in mind (records excluded, late data); then the query. The plain words are produced by the platform from the structure, never by a language model. For an answer drafted by the engine, the list of elements the query uses replaces the plain words. |

### 4.9 Apps and Home: metrics, approvals (USE)

| ID | Requirement |
|---|---|
| FR-USE-01 | The area Apps opens on the person's apps. What waits for them across all their apps — approvals and answered flags — is on Home (FR-USE-10) and in the Inbox. |
| FR-USE-02 | Inside an app, Metrics lists the certified metrics of the app that the person may read. A metric's page shows value, trend, definition, lineage and freshness. |
| FR-USE-03 | Inside an app, Agents lists the agents attached to it, what each did recently, and the approvals it holds. The person's own personal agents are listed apart (FR-PAG-01). |
| FR-USE-04 | A named approver decides on a held action: approve, reject with a reason, or ask for more. The same approval can be given in the web app, from a signed link in an email, and on a phone. |
| FR-USE-05 | An approval not given in the contract's delay escalates to the next approver, and is shown as escalated: escalation is an event of the approval, which stays Waiting, and names the approver it went to and when. |
| FR-USE-06 | Inside an app, a read-only explorer lets a Member browse and search the Live model of the app's ontologies: concepts, definitions, relationships. It opens as a list of words with their meaning; the canvas is a second view (D-089). |
| FR-USE-07 | Notifications in the app and by email, with preferences per person. |
| FR-USE-08 | Apps work on a phone: every action of an app, of Home and of the Inbox is reachable at 360 px width. |
| FR-USE-09 | The page of a record: from a row of an answer, a rule result or a breakdown, a person opens the record it names — a supplier, an order, a plant — and sees its properties, its related records through the relationships of the model (the first ten of each, with the total), the certified metrics split by it and the Live rules it matched at their last run. Its title is the property that the binding of the concept names as its label, or else its key. Everything is computed when the page opens, within the person's rights, row filter and restricted properties, and nothing is stored. A concept without data behind it has no record page, and says so (S6). |
| FR-USE-10 | Home is the first page after sign-in, for everyone: the first rows of the person's Inbox, what they opened last, their apps and, for a builder, their workspaces. In an organization with no published app it shows the first steps of FR-WSP-16. |

### 4.9a Apps (APP)

| ID | Requirement |
|---|---|
| FR-APP-01 | An app is an item of a workspace: what business users open. It is connected to one ontology or several, and can be limited to some of their domain products (FR-WSP-05). |
| FR-APP-02 | A Builder sets the app's name and description, its audience (groups), its starting questions (chosen among the target questions of its ontologies or written for the app), the metrics it shows first, the agents attached to it, whether its users may create personal agents, and whether Ask may answer with a drafted query (FR-ASK-02, step 3; off by default). |
| FR-APP-03 | An app offers its audience, within its ontologies: Ask, Metrics, the attached agents and their approvals, and the read-only model. A section with nothing to show is absent: Agents when the app allows no personal agent and has no agent attached, Approvals when no agent is attached. |
| FR-APP-04 | An app has a draft and a published version. Publishing needs approved connections, an approved audience and at least one Live release among its ontologies. Changes stay in the draft until the app is published again. Unpublishing removes it from Apps at once. |
| FR-APP-05 | A published app appears in Apps for its audience and for nobody else. Its audience needs no role on the workspace or on the ontologies. Row-level security still apply to every person. |
| FR-APP-06 | A Builder previews the app as a chosen member of its audience before publishing. Preview applies that member's rights and row filter on top of the Builder's own, so it never shows what the Builder may not read; the audit names the Builder as the actor and the member as the subject. |
| FR-APP-07 | In an app connected to several ontologies, one question can combine them through the concepts they share by reuse or equivalence. Where they share none, the app answers within each ontology and says that it cannot join them (S6). |
| FR-APP-08 | An app always reads the Live releases of its ontologies; a new release reaches it without republishing. A candidate release that removes something an app shows lists that app in its impact. |
| FR-APP-09 | Usage per app — people, questions, answers by mark, refusals, approvals given — is visible to its Builders and in Monitor. |
| FR-APP-10 | Unpublishing or deleting an app shows its audience and its usage first. |
| FR-APP-11 | The audience is part of what the Owners approve with a connection: the request shows who will read through the app. Adding a group to the audience later is a new request to the same Owners; a request they refuse leaves the audience unchanged and stays in the history as refused. Removing a group takes effect at once. |

### 4.10 Agents (AGT)

| ID | Requirement |
|---|---|
| FR-AGT-01 | An agent is an item of a workspace. A builder creates it from a sentence and a template. The system drafts a contract, which is the picture of the agent in its editor. A contract says whether the agent uses a language model or follows fixed steps. |
| FR-AGT-02 | A contract holds: purpose; owner group; triggers (FR-AGT-16); data access — concepts, properties, row filter; the actions it may request, each with a mode: Automatic, Requires approval or Not allowed, Requires approval by default; the agents it may send a task to, each with one of the same three modes, none by default (FR-AGT-18); approval — the group it is assigned to and the delay before escalation; channels for its messages; limits — monthly budget, actions per run, runs per day, tasks per day; class; test cases. The class is derived by the platform from the modes, never typed: Read-only (no action), Supervised (every action requires approval), Autonomous (at least one action is Automatic). |
| FR-AGT-03 | A contract is Draft until it is submitted for approval. The agent connects to the ontologies it reads and to the actions it may request (FR-WSP-05), and the Owner registers it: it is then Live. An Autonomous contract needs a Governor as well; so does any later change that widens what the agent reads or moves an action to the mode Automatic. An agent reads the Live release of its ontologies; replay (FR-AGT-07) runs it against a candidate release before that release goes Live. |
| FR-AGT-04 | An agent built in Ontaix runs only through the gateway with tools limited to its contract. Every tool call is checked against the contract at call time. |
| FR-AGT-05 | An action requested in the mode Requires approval creates an approval with durable statuses: requested, waiting, approved, rejected, expired, executed, failed. It survives a restart, and the action is executed exactly once after approval. |
| FR-AGT-06 | Messages leave through registered channels only: in-app message, email, webhook. An Administrator registers the email and webhook channels in Admin portal › Channels. The contract says whom an agent may write to, and gives each message a mode, like an action: Automatic, Requires approval or Not allowed. A channel tells; it never changes a client system: only an action does (FR-ACT-01). |
| FR-AGT-07 | Replay runs an agent on a past period in dry-run against a candidate release and reports what it would have read, proposed and requested, against its tests. |
| FR-AGT-08 | Every run has a trace: trigger, what was read (references, not rows), tool calls, rules and metrics evaluated by the platform, outputs, approvals, cost, duration. |
| FR-AGT-09 | Pause and resume: one agent, by its Owner or a Governor; one platform or all agents, by a Governor. A paused agent is stopped: it is refused at its next call, within 5 seconds, and starts no run until it is resumed. |
| FR-AGT-10 | Cost per agent, per platform and per month: calls, tokens where known, money. A budget that is reached stops the agent and notifies its owner. |
| FR-AGT-11 | An agent built elsewhere is registered with its name, platform, owner and identity, receives gateway credentials under one of two grants (FR-GTW-02), and works under the same contract. It can be created from its agent card (FR-AGT-19). The credentials are shown once; they can be rotated and revoked, and both are audited. It is governed and measured for what passes through the gateway, and the product says so (S6). |
| FR-AGT-12 | A caller without a registered, enabled identity is refused and the attempt is logged. |
| FR-AGT-13 | Templates in v1: follow up on a state; follow up on a rule; answer questions for a team; daily or weekly digest of a domain product; process analyst (recommendations only). |
| FR-AGT-14 | **Later**: import the agent inventory of other registries. |
| FR-AGT-15 | Every agent of a team — built in Ontaix or elsewhere — has a review date, six months after its registration by default (organization policy). Before it, its Owner receives the agent's last runs, its cost and its approvals, and confirms it, which sets the next date, or retires it. An agent not confirmed by its date is paused and listed as an open risk. A personal agent has no review: it stops when its person loses access to the app. |
| FR-AGT-16 | Triggers: a trigger starts an agent and does nothing else. Six types: State — a record enters a state, or stays in it longer than a set time; Rule — a rule matches; Schedule; Question — a person asks in an app; API call — an outside system calls the gateway (FR-GTW-09); Agent task — a registered agent sends a task (FR-AGT-18). A trigger is defined in one place, the contract; the process map only shows it (FR-PRO-06). State and rule triggers are checked on a schedule, inside the limits of FR-DAT-05; version 1 has no real-time trigger and says so in the contract. |
| FR-AGT-17 | An automation built in another tool — a flow, a bot, a scripted job — is registered like an agent built elsewhere (FR-AGT-11), with the same contract, and its contract says that it follows fixed steps. Ontaix has no workflow item of its own. |
| FR-AGT-18 | Tasks between agents. An agent sends a task to another agent only when its contract names that agent, with a mode: Automatic, Requires approval — a person sees the receiver and the text of the task before it leaves (FR-AGT-05) — or Not allowed. The pair is a connection (FR-WSP-05) that the Owner of the receiving agent approves. The receiver accepts tasks only with the trigger Agent task; one task is one run with its trace: the agent the task comes from, its text, what was read, the tool calls, the output, the agent it is returned to. A run started by a task uses only what both contracts allow: the common part of their data access, both row filters, and for an action the stricter of the two modes; the contract of the sender shows it as Effective access, with what is Not included. A task to an agent built in Ontaix does not change the class of the sender; a task to an agent built elsewhere counts like an action, with Requires approval by default. A task carries the chain of agents: an agent already in the chain is refused, and the depth is 3. What comes back is content: it cannot change a contract and reaches the model as untrusted text. A personal agent sends and receives no task (D-177 to D-180, D-184). |
| FR-AGT-19 | Agent card. An agent built elsewhere can be created from its A2A agent card: a person gives the address of the card, and the platform reads it and fills Name and Purpose and shows Version, Protocol, Authentication, A2A address and Skills; Platform, Owner and Location are typed. The card is optional: without it the agent can call the gateway and send tasks, and cannot receive one. The card is stored as approved. Read again compares: when the address, the skills or the authentication differ, tasks to that agent stop until its Owner accepts the new card. What a card says is data: it is shown to people and never followed as an instruction (D-181). |

### 4.10b Actions (ACT)

| ID | Requirement |
|---|---|
| FR-ACT-01 | An action is an item of a workspace: one change that may be made in a client system. Its definition names the concept it applies to, the transition it performs — from which state to which state — and the properties it sets. For each property the definition says where the new value comes from: a fixed value, the state of the transition, or a value given with the request, of the property's type and inside the bounds the definition sets (allowed values or a range). A person and an agent give values only that way. It has an Owner. |
| FR-ACT-02 | An action writes through a target system of its own, never through a data source, which stays read-only: a REST API call, or a signed webhook to the client's own automation tool. The target has its own service account, kept in the secret store, and "Test connection". An action never writes by SQL into a client table. **Later**: a tool of a third-party MCP server as a target. |
| FR-ACT-03 | Conditions: the state the record must be in, and the rules that must hold. They are checked when the action is requested and again just before it runs; a condition that fails blocks the action with its reason. |
| FR-ACT-04 | Permissions: the groups of people who may request the action, and one switch that opens it to agents. For an agent, the mode comes from its contract (FR-AGT-02). An action that an agent may run in the mode Automatic needs a Governor (FR-AGT-03). |
| FR-ACT-05 | One run changes one record. Before approving, the approver sees, for each property, the current value and the new value. Those values are read at that moment and are not stored: the approval and the audit keep the record identifier and the names of the properties (NFR-PRV-01). |
| FR-ACT-06 | Execution: once approved, or at once in the mode Automatic, the action runs exactly once (FR-AGT-05). The call carries an idempotency key. The result is recorded — succeeded, or failed with the answer of the target system — and shown to the requester and to the approver. A failed run is retried a bounded number of times, never after a refusal of the target. |
| FR-ACT-07 | After a run that succeeded, the state of the record is read again at the data source at the next check, and the state history shows the transition (FR-MOD-26). |
| FR-ACT-08 | An action is Draft until it is submitted for approval; approved by its Owner and by the Owner of the domain product of its concept, it is Live. Its tests are test cases with an expected result, Allowed or Blocked; a test evaluates the conditions and the permissions and never writes. Preview shows the change on a chosen record, as FR-ACT-05, without running it. |
| FR-ACT-09 | An app can offer an action on the page of a record, and an agent can request it through the gateway. Both follow one path: same conditions, same permissions, same approval, same audit (S3). |
| FR-ACT-10 | Pause and resume: an action, by its Owner or a Governor. A paused action refuses every request with that reason. Limits: runs per day, per action. |
| FR-ACT-11 | Every request, approval, rejection, run and failure of an action is audited, with the person or the agent that asked, the approver and the identifiers of FR-ACT-05. |

### 4.10a Personal agents (PAG)

| ID | Requirement |
|---|---|
| FR-PAG-01 | A business user can create a personal agent inside an app, for themself. A personal agent watches or summarises what that person may already see in the app, and tells only that person. It belongs to its person and its app, not to a workspace: it is not an item, has no folder, no exported definition and no recycle bin. |
| FR-PAG-02 | Four templates in v1: watch a metric (above, below, or changed by more than a value); watch a rule (new cases); a summary on a schedule (chosen metrics, what changed, what waits for me); follow a question (run a saved question on a schedule and send the answer). |
| FR-PAG-03 | Creation starts from a sentence or from a template. The system drafts the recipe; the person reviews it as a short form — what, when, how to be told — and sees what the agent would have sent over the last 30 days before creating it. |
| FR-PAG-04 | A personal agent reads only inside the app it lives in, with the rights and the row filter its person has at the moment of each run, on the Live release. It gives no access the person does not already have. |
| FR-PAG-05 | A personal agent tells only its person: in the app, and by email if the person chose it. It has no other action: it never sends to anyone else, never requests an approval and never proposes a change. |
| FR-PAG-06 | A personal agent is a stored recipe that the platform runs. No language model takes part in a run (S2). Every figure in a message is a certified metric, a rule count or the result of a stored selection that the platform compiles, with its definition one click away (S1). A question that was answered by a drafted query cannot be followed: the page says so and offers to ask a builder (FR-PAG-12). |
| FR-PAG-07 | Limits are set by organization policy and counted per person and per app: the number of personal agents (default 5) and the most frequent schedule (default hourly). Runs count in the daily query budget of each data source, like every other query. An agent that reaches a limit says so. |
| FR-PAG-08 | The Builder of an app decides whether the app allows personal agents, and which templates. The organization policy can switch them off everywhere. No approval is needed for each personal agent. |
| FR-PAG-09 | A person can pause, change and delete their personal agents, and see what each one sent. A personal agent stops when its person loses the app, and pauses after 60 days if none of its messages was opened. |
| FR-PAG-10 | Every personal agent is in the registry, apart from the other agents: person, app, template, last run, cost. A Governor can pause one, all those of an app, or all of them, within 5 seconds. |
| FR-PAG-11 | A candidate release lists the personal agents that read what it changes. When what an agent reads no longer exists, the agent pauses and tells its person why. |
| FR-PAG-12 | When a person wants more than a personal agent may do — tell a colleague, write to a supplier, act — the same page sends the wish to the builders of the app as a request, in the person's words. The person is told the outcome. |
| FR-PAG-13 | **Later**: personal agents that act; sharing a personal agent with a colleague. |

### 4.11 Gateway (GTW)

| ID | Requirement |
|---|---|
| FR-GTW-01 | The gateway is the one door for everything outside Ontaix: MCP for agents, REST for applications, A2A for tasks between agents (FR-GTW-10). Tools are generated from the Live releases of the ontologies the agent is connected to and from the caller's contract: search concepts, get concept, list metrics, get metric, check rule, ask, propose change, propose recommendation, request action, get approval, get events, send task (to an agent the contract names, FR-AGT-18) and start agent (the trigger API call, FR-GTW-09). A contract says whether `ask` may return Generated answers to the agent; by default it returns Certified answers only. |
| FR-GTW-02 | Agents authenticate with short-lived tokens issued for their registered identity. The gateway follows the authorization part of the MCP revision it serves: it is an OAuth 2.1 resource server, publishes its Protected Resource Metadata (RFC 9728) and accepts only tokens issued for it. Agents are registered clients of the authorization server of Ontaix. An agent built elsewhere receives its token under one of two grants, chosen when it is created: Client credentials, or Authorization code with PKCE, a registered redirect address and refresh tokens. Version 1 has no dynamic client registration and no API key. The gateway address must be reachable from the outside platform (D-174). |
| FR-GTW-03 | Deny by default: a call outside the contract, the row filter, the rate limit or the budget is refused with a reason the agent can read. |
| FR-GTW-04 | Every call is logged and metered: agent, tool, model references, release, duration, result size, tokens where a language model is used. |
| FR-GTW-05 | Read, propose and request: the gateway has no tool that writes to the model. The only change to a client system is an action (FR-ACT-01), asked through `request action`: its conditions, its permissions and the mode of the caller's contract apply, and nothing else writes. (Carried rule, extended) |
| FR-GTW-06 | Ask in an app, exports and the gateway use the same policy engine (S3). |
| FR-GTW-07 | Responses can stream. Events (rule fired, approval changed, release live) reach an agent in two ways: a signed webhook the agent registered, or `get events` with a cursor. The gateway keeps no session: any request can be served by any instance. |
| FR-GTW-08 | An application — a portal, a script, a BI tool — is registered like an agent built elsewhere (FR-AGT-11) and works under a contract. For each contract the gateway publishes the OpenAPI description of exactly what that contract allows, generated from the Live releases. Ontaix publishes no SDK per language in version 1. |
| FR-GTW-09 | An outside system starts an agent by calling the gateway: the trigger "API call" of FR-AGT-16. The call names the agent and passes identifiers only; the contract decides what the agent may then read and request. |
| FR-GTW-10 | The gateway is the only A2A door, in both directions. An agent with the trigger Agent task has its own address under the gateway and its agent card. Without a token the card gives name, purpose, version, address and authentication; the skills are in the card read with a token; no list of agents is served without a token. Version 1 serves A2A 1.0 over the JSON-RPC binding with the operations SendMessage, GetTask and CancelTask, and also accepts the earlier wire format (version header empty or 0.3, the earlier method names, the card at its earlier well-known path). A task that lasts is read again with GetTask. Tokens, limits, the log and the pause are those of every gateway call; a caller with no registered identity is refused and listed (FR-AGT-12). **Later**: the HTTP+JSON and gRPC bindings, streaming, push notifications, signed cards (D-182). |
| FR-GTW-11 | To send a task to an agent built elsewhere, the gateway signs in the way the card of that agent asks: OAuth 2.0 client credentials; OAuth 2.0 authorization code with a stored refresh token, after one sign-in by a person; or an API key in a header. The secret lives in the secret store and is never shown again; Connection details show "Credentials: Not set" until someone sets them, and no task leaves before (D-183). |

### 4.12 Recommendations (REC)

| ID | Requirement |
|---|---|
| FR-REC-01 | A recommendation has a statement, a target (process step, concept, rule or metric), a proposed change and evidence. It is made by the process analyst or by any registered agent through the gateway. |
| FR-REC-02 | The platform recomputes the evidence itself and assigns the strength: "Reasoned from the model", "Supported by the data", "Confirmed by replay". An agent cannot set the strength. |
| FR-REC-03 | Detectors of the process analyst in v1: a concept, rule or metric that no step uses; a step with no rule or no data; a rate that differs between segments beyond a minimum sample and effect size; a control that happens after the action it should precede; loops and rework; a threshold whose change would alter the outcome. |
| FR-REC-04 | Replay computes, on a past period, how many cases the proposed change would have reached and what it would have cost (extra checks, extra approvals). |
| FR-REC-05 | The Owner accepts or dismisses every recommendation, whatever its strength. A dismissal needs a reason. When the effect cannot be measured, the recommendation says so. |
| FR-REC-06 | Validating changes nothing in the model. It drafts ordinary proposals (step, rule, metric, contract change) that follow the normal approval and release path. |
| FR-REC-07 | A dismissed recommendation is kept with its reason and is not made again unless its strength rises or its measured effect changes by more than the organization's threshold. |
| FR-REC-08 | When a recommendation is accepted, its measure, baseline period and follow-up period are fixed. The measure is a certified metric or the count of a Live rule; where none fits, the recommendation says that its effect cannot be measured yet (FR-REC-05) and offers to define the metric. After release, the result is computed and recorded with its method: comparison group, or before and after. |
| FR-REC-09 | Open recommendations are ranked by expected reach; duplicates are merged; an organization limit caps open recommendations per domain product. |
| FR-REC-10 | An agent cannot make a recommendation that increases its own permissions. |

### 4.13 Value (VAL)

| ID | Requirement |
|---|---|
| FR-VAL-01 | The value ledger lists entries of three types — gained, protected, saved — each with its source object, measure, period, query and method label: measured, before and after, or assumption. |
| FR-VAL-02 | Money appears only through rates the client defines as certified metrics (for example the cost of one late day). Without a rate, the ledger shows business units only. |
| FR-VAL-03 | Time to Live per domain product, from first capture to first Live release, is computed from the audit log and shown with the measures of health (FR-VAL-10). |
| FR-VAL-04 | The demand list holds the questions that had no certified answer. Refused questions are grouped by the missing concept or binding; questions answered with the mark Generated are grouped by their selection, whatever the wording and the period. Each line says what would certify it — a binding, a metric or a rule — and offers that action to a Builder: the binding page of the concept, or a new metric or a new rule that opens with the selection of the question. The list is ranked by the number of distinct people and agents who asked. |
| FR-VAL-05 | Cost per outcome for each agent: money spent per approval and per executed action, beside the business amount handled where a rate exists. |
| FR-VAL-06 | Incidents stopped: blocked releases and refused calls, each with the people and agents it would have reached. They are entries of the ledger, of the type protected. |
| FR-VAL-07 | An evidence pack can be exported for a metric, a rule, an agent or a release: definitions, lineage, tests, approvals, action runs, audit extract and its integrity proof, as PDF and JSON. |
| FR-VAL-08 | The conformance report of an ontology, for a period: the statements with their verdict (FR-KNW-24), the gaps with their figures and their resolution (FR-MOD-27), and what was proposed from data (FR-DAT-22). It is exported as PDF or as JSON, where every figure keeps its link. The comparison of answers with and without the model stays Later (D-090, D-160). |
| FR-VAL-09 | A value report for a chosen period, for the sponsor: people and questions per app; coverage of target questions; ledger entries by type with their method label; approvals requested, given and executed; incidents stopped; time to Live; reuse; cost. Every figure opens its source in the product; none is typed by hand (S1). Export as PDF and JSON. |
| FR-VAL-10 | Measures of the model's health, computed from the system of record and shown in Governance › Value: coverage of target questions; answers flagged wrong and how each flag ended; proposals from knowledge approved as drafted, corrected or rejected; share of concepts reused by reference; time from first material to first Live release and to first approval. |

### 4.14 Catalog, Monitor and Governance (GOV)

| ID | Requirement |
|---|---|
| FR-GOV-01 | Overview: coverage, share of certified metrics, usage, open risks (elements without an owner, stale data, agents without contract or past their review date, deprecated elements still in use, releases at risk). |
| FR-GOV-02 | Inbox: everything that waits for this person, in one list — proposals, conflicts, connection, audience and access requests, requests for an agent, releases, contract changes, agent reviews, escalated approvals, recommendations, flags, the questions of a knowledge item (FR-KNW-19) and the gaps of an ontology (FR-MOD-27). |
| FR-GOV-03 | Lists with filters, sort, search, CSV export and deep links for: workspaces, knowledge, data sources, bindings, ontologies, domain products, releases, concepts, relationships, rules, metrics, processes, agents, apps, connections, approvals, recommendations, users, groups. Each list can be filtered by workspace. |
| FR-GOV-04 | Lineage page (FR-DAT-10) for any statement, column, property, concept, state, transition, rule, metric, process, agent or action. The connection map draws every connection of FR-WSP-05, each type of item in its column, down to the people each app reaches (D-162). |
| FR-GOV-05 | Registry: every registered agent from every platform, with owner, status, contract, reads, cost and last activity. Personal agents are listed apart, by app and by person. Unregistered callers seen at the gateway are listed separately. The registry can be grouped by platform, with the agents, calls and cost of each. |
| FR-GOV-06 | Cost: language-model and agent cost by purpose, agent, platform and month, against budgets. (LLM part carried) |
| FR-GOV-07 | Each list shows only what the viewer's scope allows. |
| FR-GOV-08 | Nothing without an owner: a domain product, an app or an agent whose owner group has no active member is an open risk of the Overview, and the Governors are told. Until a new owner is named, the approvals that the missing owners would give go to the Governors. |

### 4.15 Access and identity (ACC)

| ID | Requirement |
|---|---|
| FR-ACC-01 | Sign-in with local accounts: email and password, the password policy of v1 (at least 12 characters), throttling, server-side sessions. A session ends after 60 minutes without activity and after 12 hours in all; both limits are organization settings (A-043). (Carried, extended) |
| FR-ACC-02 | Single sign-on per organization through OpenID Connect, with users created at first sign-in in a default group. Authorisation stays native. |
| FR-ACC-03 | Two-step verification (a time-based one-time password) for local accounts, enforceable per organization and always required for Administrators and Governors on local accounts. A person enrols from the profile, or at the next sign-in when it is required. A lost device is replaced with a recovery code or, without one, by a reset that an Administrator performs and that is audited. |
| FR-ACC-04 | Groups, roles and scopes as in section 1: organization, workspace, ontology, domain product. Role changes are audited and take effect at the next request. |
| FR-ACC-05 | One account can belong to several organizations and chooses one at sign-in. (Carried) |
| FR-ACC-06 | Invite, disable and remove users. An invitation is an email with a link, valid for 7 days, by which the person chooses a password or signs in with the company account (A-034). A removed user's open proposals stay, attributed. |
| FR-ACC-07 | The operator's portal, apart from the shell of an organization, with audited, time-limited entry into an organization for support. (Carried: the super admin portal of v1) |
| FR-ACC-08 | User provisioning by SCIM 2.0: the client's identity provider creates, updates and deactivates users and groups in Ontaix. A deactivated user loses access at the next request and their personal agents stop. A synchronized group can receive roles and be the audience of an app like any group; it is changed only in the identity provider. (Moved from Later, D-120) |
| FR-ACC-09 | Request access: a person who opens a link to an app, an item or a page they may not see is told what it is and who can grant access, and can send a request with a reason. It reaches the Administrators who can add the person to a group that has access, in their Inbox; the Builders of the app see it too. The person is told the outcome. |
| FR-ACC-10 | Erase a person: on request, an Administrator erases a person's name, email address, the text of their questions and messages, their personal agents and their notifications in their own organization, and closes their membership there; the account itself, with its name, email address and password, is erased when it holds no other membership. Their approvals, proposals and audit entries remain under an opaque identifier, so the audit chain stays valid; the erasure is itself an audit entry without personal data. Names in the audit log, its exports and evidence packs are resolved when they are shown or built, so an erased person appears there only as that identifier. A person provisioned by SCIM is erased once the identity provider has removed them, so that a later synchronization does not create them again. |
| FR-ACC-11 | Forgot password: a person with a local account asks for a link by email. The page says the same thing whether or not the address has an account. The link works once, for one hour; it opens a page to choose a new password, which ends the person's other sessions and is audited. |

### 4.16 Audit (AUD)

| ID | Requirement |
|---|---|
| FR-AUD-01 | An append-only audit log records every approval, rejection, connection, publication of an app, release, rollback, policy and setting change, connection, sign-in, role change, agent call that was refused, approval and execution. Each entry names its actor and, where someone else's rights applied, its subject: an agent acting for a person, a Builder previewing as a member, an operator in a support session. Entries hold identifiers, never a name or a text that a person typed. (Carried, extended) |
| FR-AUD-02 | Audit entries are chained by hash per organization. A verification command and an API check the chain; the result appears in evidence packs. |
| FR-AUD-03 | The log can be filtered, searched and exported. Retention is an organization setting with a floor of one year. After a retention purge the chain still verifies from the first entry kept, and the purge is itself an entry. |
| FR-AUD-04 | Platform-level audit of operator actions. (Carried) |

### 4.17 Administration (ADM)

| ID | Requirement |
|---|---|
| FR-ADM-01 | Organization settings: session limits, four-eyes policy, data policy, language-model policy, personal agents policy, budgets, notification defaults, retention — of data and of the recycle bin — the review period of agents, and the switches of v1 that stay — live capture, voice input, uploads, animations. Each change is audited. Animations is the one setting for motion: when it is off, the canvas places cells directly and the change of FR-PRO-10 is immediate, for everyone of the organization (D-172). |
| FR-ADM-02 | A page states where data is processed and by whom: the region of the application, of each language model, of speech and OCR and of email, with the sub-processor that runs each. |
| FR-ADM-03 | Before an organization is deleted, an Administrator can export it: its models as ontology files, its metrics and rules, the settings of its apps and agents, and its audit log with its integrity proof. Deleting an organization removes its data from the application database, the engine store, the object store and the secret store, and leaves a platform audit record. |
| FR-ADM-04 | Usage against limits and caps is visible to the Administrator. (Carried, extended) |
| FR-ADM-05 | The sign-in, the invitation and About Ontaix link to the privacy notice and the terms of use that the operator publishes. Their texts are the operator's documents, not the product's. |
| FR-ADM-06 | Help is a menu: Help for this page, which opens its article in a new tab; Contact support, which shows the support address the operator sets for the organization and the support reference of the last error, ready to copy; About Ontaix, with the version, the notices of its third-party components, the privacy notice and the terms of use. |

## 5. Non-functional requirements

### 5.1 Security (SEC)

| ID | Requirement |
|---|---|
| NFR-SEC-01 | Tenant isolation by row-level security in the database and by separate engine stores per organization; isolation is tested for every table and endpoint. |
| NFR-SEC-02 | TLS 1.2 or later everywhere; data encrypted at rest; secrets only in the secret store. |
| NFR-SEC-03 | The application meets OWASP ASVS level 2 for the controls that apply; a mapping is kept in `docs/security/`. The threat model of the gateway and of the agents covers each risk of the OWASP Top 10 for Agentic Applications (2026 edition), with the control and the test that answer it. |
| NFR-SEC-04 | Content read from documents, transcripts, databases and agents is treated as data, never as instructions. Tool permissions are enforced by the policy engine whatever a model outputs. |
| NFR-SEC-05 | Every query sent to a client data source is parsed, validated against the release, planned, limited and read-only (single SELECT, no DDL, no DML, no multi-statement). Query text written by a language model reaches a data source only on the drafted path of FR-ASK-02, after the checks of that path. |
| NFR-SEC-06 | Static analysis, dependency and secret scanning on every pull request; an independent penetration test before the first client; no open critical or high finding at release. |
| NFR-SEC-07 | Uploads are type-checked from their bytes, size-limited and scanned; recordings and documents are stored encrypted and removed per policy. |
| NFR-SEC-08 | Each release carries a software bill of materials, in SPDX or CycloneDX, and the notices of its third-party components, among them the Apache 2.0 notice of NVIDIA's engine. A component whose licence is not allowed fails the build. |
| NFR-SEC-09 | A change to a client system is made only by an action: through its own target and service account, one call per run, with a payload the platform builds from the action's definition and the values a person saw — never from text written by a language model. The threat model covers the write path: the scope of the service account, replay, forged approval, a target that answers twice. |

### 5.2 Privacy and client data (PRV)

| ID | Requirement |
|---|---|
| NFR-PRV-01 | By default no client row is stored. Results are streamed to the user and discarded; evidence holds counts, keys and hashes. The state log holds hashed record identifiers, states and times (FR-MOD-26). In version 1.1 a dataflow stores its output tables, only for an organization whose data policy allows it (FR-DFL-04). |
| NFR-PRV-02 | Language models that receive client content run in deployments that process data in the EU data zone and do not train on it. A deployment that cannot guarantee this is not used for client content. The adapter chooses, per purpose, a deployment allowed for the organization's data zone; which model serves a zone is decided by the evaluations of the test plan, not fixed in code. |
| NFR-PRV-03 | A data map lists every category of data stored, where, for how long and why. It is generated from the schema and kept in `docs/security/data-map.md`. |
| NFR-PRV-04 | Retention periods are settings; purges run on schedule and are audited. |
| NFR-PRV-05 | AI transparency: a person is told, where it happens, that an answer, a draft or a message was produced by an AI system. A drafted element keeps the label "Drafted by AI" until a person approves it. Exported generated text carries a machine-readable mark. (Article 50 of the EU AI Act applies since 2 August 2026; how the Act classifies Ontaix is a legal review for the owner.) |
| NFR-PRV-06 | Ontaix sets only the cookies the service needs to work — session and security — and no analytics or tracking cookie, so it asks for no cookie consent. |

### 5.3 Reliability (REL)

| ID | Requirement |
|---|---|
| NFR-REL-01 | Availability of 99.5% per month for v1 in one region. |
| NFR-REL-02 | Recovery point 15 minutes, recovery time 4 hours; restore is tested monthly. |
| NFR-REL-03 | All background work runs as durable jobs with leases; a job whose worker dies resumes at its last completed step, without repeating a model call or an action. All mutating calls from agents and from the Studio carry idempotency keys. |
| NFR-REL-04 | When the language model, the engine or a data source is unavailable, the affected functions say so and the rest of the product keeps working. |
| NFR-REL-05 | Database changes are deployed without downtime (expand, migrate, contract). |

### 5.4 Performance and scale (PRF)

| ID | Requirement |
|---|---|
| NFR-PRF-01 | Pages render in under 2 seconds at the 95th percentile, excluding data source query time. |
| NFR-PRF-02 | The canvas stays at 60 frames per second with 2,000 visible concepts and supports 20,000 concepts per organization. |
| NFR-PRF-03 | A certified answer served from a stored result returns in under 1 second; computed, it adds under 1 second to the data source's own query time; a generated answer returns in under 15 seconds at the 95th percentile on the reference data. |
| NFR-PRF-04 | Discovery of 200 tables completes in under 30 minutes on the reference data. |
| NFR-PRF-05 | The v1 footprint supports 50 organizations, 500 concurrent users, 200 agents and one million gateway calls per month; API, gateway and workers keep no session and scale by adding instances; heavy work is sent to the client's platform (FR-DAT-18); each organization has quotas on queries, gateway calls and action runs. |

### 5.5 Operations (OPS)

| ID | Requirement |
|---|---|
| NFR-OPS-01 | Traces, metrics and logs through OpenTelemetry; dashboards and alerts for availability, errors, latency, job backlog, data source errors, model errors and cost. Spans of language-model and agent calls follow one pinned version of the OpenTelemetry conventions for generative AI, which are not yet stable; audit, cost and the registry never depend on them. |
| NFR-OPS-02 | Runbooks for every alert, for restore, for rollback of the application, for a compromised credential and for a security incident. The incident runbook contains, keeps the evidence and tells the client's Administrators without undue delay, so that the client, as controller, can meet its own duty to notify (GDPR, Article 33). |
| NFR-OPS-03 | Environments: local, test (ephemeral, in CI), dev, prod. Prod is separate from dev in network, database and secrets. |
| NFR-OPS-04 | Deployments are automated from the repository, reproducible and reversible. |

### 5.6 Usability and accessibility (UXA)

| ID | Requirement |
|---|---|
| NFR-UXA-01 | The UX specification is met, the owner's design principles of its section 0 and the do-not rules of its section 2.2 included; every screen passes the UX review protocol of `docs/03-ux-specification.md`. |
| NFR-UXA-02 | WCAG 2.2 level AA: complete keyboard access, visible focus, labels, contrast. |
| NFR-UXA-03 | English only (D-131): every screen, message, email, export, help article and answer, from one message catalogue. Dates are written as 26 Nov 2026, numbers with a comma for thousands and a point for decimals, times in the person's time zone; plurals are correct. |
| NFR-UXA-04 | Current and previous versions of Chrome, Edge, Firefox and Safari; responsive from 360 px. |
| NFR-UXA-05 | A first-time Builder connects a data source and gets a first certified metric without help in under 60 minutes on the reference data; a first-time Builder goes from an uploaded transcript to a first approved concept in under 20 minutes, and publishes a first app in under 10 minutes; a first-time Member opens an app and gets a first certified answer in under 2 minutes, and creates a first personal agent in under 3 minutes. A first-time Administrator takes a new organization from the first sign-in to a published app with one certified metric in under three hours of work (`docs/10-the-first-day.md`). All are measured by scripted usability runs. |

### 5.7 Portability and maintainability (PRT)

| ID | Requirement |
|---|---|
| NFR-PRT-01 | No Azure-only dependency in application code: secrets, object storage, speech, OCR, language model and email are behind adapters. The same Helm chart runs on Azure and on a plain Kubernetes cluster; CI proves it. |
| NFR-PRT-02 | The discovery and query engine is behind our own interface and can be replaced without changing the API or the Studio. |
| NFR-PRT-03 | Contracts first: OpenAPI, database schema, event catalogue, MCP tool catalogue and design tokens are versioned files that code is generated from or checked against. A published interface — the REST API and the MCP tools of the gateway, the webhooks, the SCIM endpoint — changes without breaking its clients: a breaking change is a new version, and the previous one keeps working for at least six months, with a notice in each response. |
| NFR-PRT-04 | Every requirement of version 1 in this document — each Must, and each Should that is built — has at least one automated acceptance test that names it. |
| NFR-PRT-05 | Meaning never names a table. Rules, metrics, processes, agent contracts and actions refer to concepts, properties and states only; bindings alone name tables and columns. When a client changes a system, its bindings change and nothing else: a test binds one concept to another dataset and every rule, metric and process still passes. |
| NFR-PRT-06 | No code per client. What is specific to a client is content — items and their definitions (FR-WSP-20). One build serves every organization; no branch, flag or deployment exists for one client. |

## 6. Success measures for version 1

1. The six proofs of `docs/05-test-and-quality-plan.md` pass on every build.
2. On the reference data, questions are answered correctly at least 30 points more often with the
   model than without it, on the same language model.
3. A pilot client runs one domain product Live on its production data, used through a published
   app, for two weeks with no blocking defect.
4. The value ledger of the pilot holds at least one measured entry of each type.
5. The value report of the pilot is produced from the product, with the coverage of the target
   questions agreed with the client at the start.

## 7. Out of scope for version 1

- Engines other than those of FR-DAT-02; API and streaming data sources.
- Writing into a client system other than through an action; writing by SQL; an action that
  changes more than one record in a run; a tool of a third-party MCP server as a target.
- Dataflows and loaded datasets, and changes brought back from a Git repository: version 1.1.
- Running a process; triggers in real time; streaming.
- Connectors to business applications; an SDK per language; a library of templates.
- Importing or controlling agents inside other platforms beyond the gateway.
- Live synchronisation with other ontology products.
- A relay installed at the client; installation in a client's own cloud.
- A marketplace of templates; billing.
- SAML single sign-on; streaming the audit log to a SIEM (D-120).
- Free-design reports and dashboards; a live connection for BI tools.
- Moving an item between workspaces; personal workspaces; access rules on a folder.
- Personal agents that act, or that are shared between colleagues.
- Import of Apache Ossie files; answers quoted from knowledge material that was never modelled.
- The semantic models of BI tools other than Power BI as a type of data source (FR-DAT-19).
- Running questions with and without the model, in an ontology or in the conformance report (D-090).
- Between agents: the HTTP+JSON and gRPC bindings of A2A, streaming, push notifications and signed
  agent cards (FR-GTW-10); following one record on the process view; a process exported in BPMN
  (A-052).
- Export of the certified metrics in the Apache Ossie format, until the format has a release (D-123).
- Properties of one concept taken from a second data source (D-086).
- Monitoring answers and agent approvals for bias by protected characteristic, as Apollo does
  (story 6-5); it needs the restricted properties of FR-DAT-21 first.
- The product in another language, and the translations of the model (D-131).
- Keys managed by the client, and access limited to the client's network addresses.
- The demo animation of v1 ("demo brain") in any client environment.
- The starter vocabulary that v1 proposed for a new company; the settings of v1 that the new
  structure replaces; an accent colour of its own for an organization (D-105).
- Any Microsoft Teams or Copilot surface: the owner does not want either in the app (D-079).
