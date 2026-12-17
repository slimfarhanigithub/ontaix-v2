# Ontaix V2 — Product vision

Approved by the owner on 2026-11-25. Workspaces, apps, knowledge, folders and personal agents
added the same day at his request. Two sentences about the agents of other platforms were made
exact the same day, with the aims of section 5 named as aims (decision D-093). How the product
works end to end and what it is built from: `docs/09-how-it-works-and-components.md`. The first
day of a new organization, step by step: `docs/10-the-first-day.md`. On 2 and 3 December 2026 the
owner brought the items to nine, added states, triggers and actions, a Git repository for the
definitions and the market's words (decisions D-135 to D-154); this text holds them. From 3 to 17
December 2026 he asked for one navigation like a full platform, the process on the ontology, a
precise path from a transcript to what is generated, the check of what people say against the
data, creating from data, an export in an open standard and tasks between agents (decisions D-156
to D-195); this text holds them too.

## 1. Vision

A company describes how its business works once, in its own words. Everything that uses this
description is then governed from one place: people, data, metrics and AI agents.

The business is run as a product. Each domain has an owner, versions and releases, exactly as a
software product has.

Ontaix sits above the data, AI and agent platforms the company already has: above, not beside. It
connects to them and does not replace them. It gives them one meaning and one point of control.
It is the Power BI of ontologies.

## 2. What it does

1. **Captures** how the business works from the people who know it. Transcripts and recordings of
   workshops and documents are uploaded once to a knowledge item, which digests them into
   statements, shown beside the material they come from. A person corrects them in their own
   words; every version is kept. A sentence can also be typed or spoken directly, and an existing
   ontology imported. The model grows live on the canvas. The breakdown is precise: only what is
   about the topic is read, a statement holds one fact with its parts, a missing part becomes a
   question and never a guess, and each file shows what every sentence gave.
2. **Models** it as products the business owns: concepts, properties, relationships, states,
   transitions, rules and metrics. Every change is a proposal with its evidence, and an owner
   approves or rejects it.
3. **Connects** the model to real data, and can start from it: an ontology, a process and metrics
   are proposed from a dataset when no workshop took place. It then checks what people said
   against what the data shows, and an owner resolves each gap. To connect: a data source is a
   read-only connection to a client system, and a dataset is the tables and columns a model may
   read. The data stays where it is. In version 1.1 a dataflow can prepare and store it first.
4. **Runs** the meaning: a rule or a metric is defined once, tested on real rows, released, and
   gives the same result to everyone. A rule also says how many records it did not evaluate.
5. **Maps the work**: a process is the map of the states a record goes through, as designed and
   as observed in the data, with what deviates and how long each transition takes. A process is
   seen on the model of its ontology and, with one switch, as a line read from left to right:
   states, steps, and under each step its action, its rules and its agent.
6. **Serves** the business through apps. An app is connected to one ontology or several and
   published to groups of people. In it they ask in their own words and see the definition behind
   each answer, follow certified metrics, act on a record, and handle the approvals that wait for
   them, at a desk or on a phone. Each person can also create a personal agent that watches a
   metric or sends a summary, for themself.
7. **Deploys and governs agents**: an agent is set up easily, as a contract that says what starts
   it, what it reads, what it may do automatically and what requires approval. Agents built in
   Ontaix, and agents and automations of any other platform that work through its gateway, are
   registered, limited, traced and costed in one place. An agent can send a task to another
   agent, in both directions, when its contract names it — and never gets more rights by asking.
8. **Acts**: an action is one change in a client system — a purchase order sent, a delivery
   confirmed — with its conditions and its approval. A person or an agent requests it; it runs
   once, and it is traced.
9. **Improves** the business: agents make recommendations on the process, the owner accepts or
   dismisses them, and the result is measured.
10. **Governs** everything: releases, lineage, audit, roles and cost, in one view across all
    workspaces, for everything that is connected to Ontaix.

Together these close one loop: a record is in a state; a trigger starts an agent; the agent
requests an action; a person approves; the action changes the client system; the record moves to
its next state.

## 3. One shell, eight areas

As in Power BI and in the platforms of the market, there is one application and one navigation.
A rail holds eight areas, and each person sees those their roles open.

| Area | For | Purpose |
|---|---|---|
| **Home** | Everyone | What waits for me, what I opened last, my apps, my workspaces. |
| **Inbox** | Everyone | Everything that waits for me, in one list. |
| **Workspaces** | Builders and owners | Create data sources, datasets, knowledge, ontologies, processes, agents, actions and apps; model, bind, define, test and release. |
| **Catalog** | Builders and above | What exists in the organization: items, domain products, concepts, rules, metrics, bindings, lineage and the map of connections. |
| **Apps** | Business users, and everyone | Open the apps published to them: ask, follow metrics, work with agents, act and approve. |
| **Monitor** | Builders and above | What runs: agents, actions, approvals, quality, cost. |
| **Governance** | Owners, governors, auditors | Releases, recommendations, value, the audit log and evidence packs. |
| **Admin portal** | Administrators | Users, groups, roles, row-level security, restricted properties and the settings of the organization. |

## 4. Workspaces, items and connections

As in Power BI, an organization is arranged in workspaces, and a workspace holds items. There are
nine types of item, in four families.

```text
Data source ─▶ (Dataflow) ─▶ Dataset ──┐
                                       ├──▶ Ontology ──┬──▶ Process
Knowledge ─────────────────────────────┘               ├──▶ Agent ──▶ Action ──▶ client system
                                                       └──▶ App    (for people)
```

| Family | Item | What it is | Connected to |
|---|---|---|---|
| Data | **Data source** | A read-only connection to a client database, data platform or files. | — |
| Data | **Dataflow** (version 1.1) | Transformation logic, as a definition in JSON, that runs on a schedule and stores its result. | Data sources |
| Data | **Dataset** | The tables and columns an ontology may read: live on a data source, or loaded by a dataflow. | A data source, or a dataflow |
| Meaning | **Knowledge** | What people said and wrote about the business: the material as received, and its statements, in versions. | — |
| Meaning | **Ontology** | The model of a part of the business, made of domain products. Its concepts are generated from the knowledge it is connected to, as proposals, and bound to the datasets it is connected to. | Knowledge, datasets |
| Work | **Process** | The map of the transitions between the states of a concept, designed and observed. | One ontology or several |
| Work | **Agent** | A registered AI agent or automation that works under a contract. | Ontologies, actions |
| Work | **Action** | One change in a client system, with its conditions, its permissions and its approval. | An ontology; its target system |
| Use | **App** | What business users open, once it is published. | Ontologies, actions |

Rules that keep this from becoming many small truths:

- **A connection is approved** by the owner of what is connected to.
- **A concept has one home.** Another ontology reuses it by reference; a second definition is a
  conflict for a Governor.
- **Apps are not arranged by workspace.** Business users see apps, not workspaces.
- **Catalog, Monitor and Governance are organization-wide**, across all workspaces.
- **Folders arrange a workspace.** Items can be created in them and moved between them. A folder
  is only a place: it changes nothing about access, connections or releases.
- **One pattern for the nine types.** New, choose the type, a short creation page made for that
  type, then the item's own editor: the item as a picture, one inspector, one bar.
- **One definition per item**: a document that can be exported, imported and kept in a Git
  repository. It holds no client data.
- **Meaning never names a table.** Rules, metrics, processes, contracts and actions speak of
  concepts, properties and states; bindings alone know the tables.

## 5. The value it brings

These are the aims of the product. Each one is measured in the pilot (requirements, section 6);
none is claimed as a result before that.

- **One meaning.** A person, a report and an agent get the same figure. There are fewer disputes
  and approvals are faster.
- **Trust.** Each answer shows its definition and its query. The product refuses instead of
  guessing. Nothing changes without an owner.
- **Control of AI.** All agents that read through Ontaix share one registry, one contract, one
  audit trail and one cost view. People keep the decisions that matter.
- **Measured gains.** A ledger shows what was gained, what was protected and what was saved. Every
  line can be checked. A value report says, for a period, how many of the questions the business
  set are answered and what the model brought.
- **Action, not only insight.** A finding becomes a change in the client's own system, approved
  by a person, executed once and traced.
- **Speed and memory.** A workshop becomes a working, governed model in days. Expert knowledge
  stays in the company, with the words of the people who gave it.
- **No migration.** It works above what the client already has.

## 6. Principles

1. The business owns the model. Technology serves it.
2. People decide. Agents and models propose.
3. Evidence travels with every change: the sentence, the rows, the query, the test.
4. One release is what everyone reads. Nothing reaches people or agents before it is tested and
   approved.
5. Neutral by design: any cloud, any database on the supported list, any agent platform or
   application through the gateway, any system that has an interface through an action.
6. Clear before complete: a smaller product that nobody finds confusing beats a larger one that
   needs training.

## 7. Vision and first version

The vision covers every platform and every direction. Version 1 delivers the whole loop, end to
end and production-ready, on a deliberate perimeter:

| In version 1 | After version 1 |
|---|---|
| SQL data sources: PostgreSQL, SQL Server, MySQL, files; Microsoft Fabric, Databricks, Snowflake and BigQuery when test accounts exist | Other engines, API data sources, streaming data sources |
| Agents built in Ontaix, and agents from any platform that call the gateway; tasks between agents over the A2A standard, in both directions | Inventory import from other agent registries; control inside other platforms; streaming between agents |
| Import of ontology files, with equivalences; export of an ontology in OWL, an open standard | Live synchronisation with other ontology products |
| A model started from knowledge or from a dataset; the check of what people said against the data | Answers compared with and without the model, in the product |
| Messages by channel; actions that change one record in a client system, by REST API or signed webhook, with approval by default | Actions on many records; a tool of a third-party MCP server as a target |
| Processes described and measured | Running a process |
| Apps made of Ask, Metrics, agents, approvals and the model | Free-design pages; a live connection for BI tools |
| Personal agents that watch and tell their own user | Personal agents that act, or that are shared |
| Eight types of item: data source, dataset, knowledge, ontology, process, agent, action, app | Version 1.1: dataflow, the ninth type, and datasets loaded by it |
| A model built with each client; definitions exported and imported as files; a workspace linked to a Git repository | Version 1.1: changes from the repository, as proposals. Later: a library of templates |
| Hosted by the owner, connected read-only to client production databases | A relay installed at the client; installation in a client's own cloud |

## 8. Glossary

One name per thing. These names are used in the product, the code and every document.

| Term | Meaning |
|---|---|
| Organization | One client tenant. |
| Area | One of the eight entries of the rail: Home, Inbox, Workspaces, Catalog, Apps, Monitor, Governance, Admin portal. A person sees the areas their roles open. |
| Home | The first page after sign-in: what waits for the person, what they opened last, their apps and their workspaces. |
| Workspace | A place where a team builds and owns items. |
| Item | One of nine types of thing a workspace holds: data source, dataflow, dataset, knowledge, ontology, process, agent, action, app. |
| Definition | The JSON document that describes one item, with a published, versioned schema. It can be exported, imported and kept in a Git repository; it holds no client data and no credential. |
| Editor | The page where an item is built: the item as a picture, one inspector, one bar to describe a change. |
| Folder | A place inside a workspace to arrange items. It carries no access and no meaning. |
| Recycle bin | Where a deleted item waits, and can be restored, until it is purged at the end of the period the organization sets. |
| Connection | The approved link by which an item uses another: a dataset on a data source; an ontology on knowledge or a dataset; a process, an agent or an app on an ontology; an agent or an app on an action. |
| Knowledge | An item that receives transcripts, recordings and documents and digests them into statements for ontologies and processes. It has a topic, keeps every version of its statements, and one version is in use. |
| Topic | What a knowledge item is about, written by a person. A sentence off the topic is not used. |
| Statement | One fact the knowledge says, of one of six types — concept, property, relationship, process step, rule, metric — with its parts, its evidence and a confidence the platform computes. |
| Part | One element of a statement, fixed by its type (for a rule: applies to, condition, limit, counted from, strength), with its origin: Said, Inferred or Not said. |
| Conflict | Two statements, or a statement and the approved model, that cannot both hold. A Governor decides. |
| Conformance | The check of what people said against what the data shows. A statement is Confirmed, Contradicted or has No data. |
| Gap | What conformance finds: a contradicted statement, statements in conflict, or a question from the data. An owner resolves each one. |
| Ontology | An item: the model of a part of the business. There is no company object: the "company" of Ontaix v1 becomes an ontology, and a concept is created directly in it. |
| Domain product | One owned, versioned slice of an ontology for one domain (for example Supply chain). |
| Concept | A thing the business talks about (Supplier, Purchase order). It has one home. |
| Relationship | A directed link between two concepts, with its name ("Supplier receives Purchase order"). |
| Property | A characteristic of a concept (promised date). |
| Restricted property | A property marked as personal data or as confidential. Only the groups named on it may read it; for anyone else it does not exist. |
| Record | One supplier, one order, one plant: an instance of a concept in the data. Its page shows its properties, its related records, the metrics split by it and the rules it matched. |
| Proposal | A requested change with its evidence, waiting for a person. |
| Inbox | Everything that waits for one person — proposals, requests, releases, approvals, flags — in one list. |
| Data source | An item: a client system Ontaix reads, through a read-only connection. |
| Dataset | An item: the tables and columns of a data source that ontologies may read. Live in version 1; loaded by a dataflow from version 1.1. |
| Dataflow | An item of version 1.1: transformation logic that runs on a schedule and stores its result for datasets. |
| Binding | The approved link between a model element and data: concept to a table of a dataset, property to column, relationship to join, state list to a column or to timestamps. |
| Rule | A sentence about the business that runs as a check on real rows. |
| Metric | A named, certified calculation ("on-time delivery rate"). |
| Certified, Generated | The two marks of an answer. Certified: a person approved the definition it uses. Generated: built for this question from approved elements, and checked. |
| Selection | The structure of a rule, a metric or a question: concepts, properties, conditions, grouping and measure. A language model may draft it; the platform compiles it into a query. |
| Target question | A question the business expects an ontology to answer. Coverage is the share answered with the mark Certified. |
| Process | An item: the map of the transitions between the states of one concept or of linked concepts, as designed and as observed. |
| State | Where a record stands in its life: a purchase order is Created, Approved, Sent. A concept has one list of states, and a record has one state at a time. |
| Transition | An allowed change from one state to another, with its role and its rules. |
| Step | A transition with its name, a verb (Create, Approve, Send). A process is read as its steps. |
| Deviation | What the data shows and the designed process does not allow: a skipped state, rework, a transition that is not designed. |
| Status | Where an item or an element stands in its own life: Draft, Proposed, Live, Paused. Never called a state. |
| Release | An immutable, tested snapshot of a domain product. Stages: Draft, Test, Live. |
| Deprecated | The status of an element that keeps working until an announced date, after which its replacement takes over. |
| Agent | An item: a registered AI agent or automation, built in Ontaix or elsewhere, that works under a contract. |
| Contract | What starts an agent, what it reads, what it may do automatically, what requires approval, and its limits. |
| Risk class | What an agent may do without a person, derived from its contract: Read-only, Supervised, Autonomous. Shown as its class. |
| Trigger | What starts an agent — a state, a rule, a schedule, a question, an API call or a task from another agent — defined in its contract; and what starts a step: a state of a related concept. |
| Task | What one agent asks of another, over the A2A standard. The contract of the sender names the receiver, with a mode. |
| Agent card | What an agent says about itself to other agents: name, purpose, address, authentication, skills. |
| Effective access | What a run started by a task may read and do: only what the contracts of both agents allow. |
| Action | An item: one change in a client system — on one record, through a target of its own — with its conditions, its permissions and its approval. The only thing that writes to a client system. |
| Mode | How an agent may use an action, or send a task to another agent: Automatic, Requires approval, Not allowed. |
| App | An item: what business users open. Connected to one ontology or several, published to groups. |
| Personal agent | A small agent a business user creates for themself inside an app. It watches or summarises what that person may already see, and tells only that person. |
| Approval | The agreement of a named person to a requested action, or to a proposal. An action that requires approval waits for it, and runs once after it. |
| Recommendation | A statement, by an agent or by the platform, that the business could work better, with its evidence, for the owner to accept or dismiss. |
| Value ledger | The account of what the model changed: gained, protected, saved. |
| Value report | For a period: usage, coverage of target questions, the ledger, approvals, incidents stopped and cost, each figure with its source. |
| Gateway | The single door through which agents and applications reach the model, the data and the actions, and through which agents send each other tasks. |
| Row filter | The rows a group may see for a concept. Row filters make the row-level security of an organization. |
| Git integration | The link between a workspace and a Git repository, in which Ontaix commits the definitions of its items. |
| Reference data | Generated databases that stand for a client's systems in the automated tests. Not a part of the product, which starts empty. |
| Operator's portal | The portal of the platform operator, apart from the shell of an organization: organizations, support sessions and the platform audit log. |
| Support reference | The reference an error shows, so that support finds what happened without asking for anything else. |
