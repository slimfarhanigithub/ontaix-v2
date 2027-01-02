# Ontaix V2 — The owner's requests

What the owner asked, and where each request is delivered. Words between quotation marks are his
own, with their spelling corrected and nothing else changed; a request without quotation marks is
given in substance. Each line names the requirements, the stories, the pages and the wave that
deliver it, or the decision that moves it after version 1.

This register is read before a wave is closed and before the product is shown to the owner: a
request with nothing behind it in the product is a defect of severity 2. The cross-check of the
kit (`tools/check-kit.py`) proves that the stories, the requirements and the pages named here
exist; the trace of story US-147 proves that each of them has a passing test.

## 1. The product

| # | The request | How it is delivered | Requirements | Stories | Pages | Wave |
|---|---|---|---|---|---|---|
| R-01 | "A very solid app", "something that a client can use it on his production environment" | The six rules S1 to S6; read-only connectors; protection of the client's data source; tested releases with rollback; an audit log that can be verified; a production environment apart; a security review and a penetration test | FR-DAT-01 to FR-DAT-05, FR-REL-01 to FR-REL-10, FR-AUD-01 to FR-AUD-03, NFR-SEC-01 to NFR-SEC-07, NFR-REL-01 to NFR-REL-05 | US-030, US-031, US-040 to US-043, US-134, US-142, US-143, US-146 | B-30, B-31, B-18, G-17 | W1, W7 |
| R-02 | "It's in my environment but can connect to the client's production dbs" | Hosted by the owner. A read-only connection to the client's databases, encrypted, from one fixed address or through a private link. No row of the client is stored by default | FR-DAT-01, FR-DAT-03, FR-DAT-04, NFR-PRV-01, NFR-PRV-02 | US-030, US-031, US-033, US-142 | B-30, B-31 | W1, W7 |
| R-03 | "Treat it like a real project with a full development team" | A team of agents, one per role, under one orchestrator; reviewers who can block; six waves, each closed by a gate | `docs/06-delivery-plan.md` | US-147 | — | All |
| R-04 | "We are going to build everything into a new project called Ontaix V2" | A new repository; Ontaix v1 carried over as code and left untouched | `docs/08-carry-over-from-ontaix-v1.md` | US-007, US-010, US-025 | B-10 | W0 |
| R-05 | "The name is Ontaix" | One name, held in one constant: header, sign-in page, emails, exports | Decision D-050 | US-001 | The shell, C-01 | W0 |
| R-06 | "I want it to take the best of ontaix, Nvidia and Apollo" | v1 as code, Apollo as ideas rebuilt and the NVIDIA adapter retained for comparison after the delegated engine decision (R-140) | NFR-PRT-02, FR-AUD-02, FR-AGT-05, FR-AGT-08 | US-010, US-025, US-101, US-134, US-141 | — | W0, W1, W5 |
| R-07 | "It proves the value from the whole solution" | The questions an ontology must answer and their coverage; the value ledger; the demand list; the cost of each outcome; the value report, every figure with its source | FR-ASK-11, FR-VAL-01 to FR-VAL-07, FR-VAL-09, FR-VAL-10 | US-087, US-120 to US-123, US-125 | B-17, G-03, G-18 | W3, W6 |
| R-08 | Above the platforms a company already has, not beside them; on any cloud | Nothing in the application depends on one cloud; agents of any platform work through the gateway under the same contract | NFR-PRT-01, FR-AGT-11, FR-GTW-01 to FR-GTW-07 | US-092, US-093, US-142 | B-40, B-41, G-10 | W4, W5, W7 |
| R-09 | English, French and German, for the portal and for everything that goes through the model | Replaced by R-18: the product is in English only (D-131) | NFR-UXA-03, FR-CAP-11 | US-001 | Every page | W0 |

## 2. Structure

| # | The request | How it is delivered | Requirements | Stories | Pages | Wave |
|---|---|---|---|---|---|---|
| R-10 | "I have my resource grouped by workspaces, in each workspace you can create an ontology, and other resource, just like power bi" | An organization holds workspaces; a workspace holds items of nine types; the area Workspaces opens on the workspaces | FR-WSP-01, FR-WSP-02, FR-WSP-04 | US-150, US-151 | B-01, B-02, B-05, B-06 | W1; the first workspace W0 |
| R-11 | "I want to be able to create a new ontology inside a tenant, like with semantic models with Power BI" | An ontology is an item; an organization holds several; a concept has one home and is reused by reference | FR-MOD-16 to FR-MOD-19 | US-025, US-151, US-153, US-154 | B-09, B-10, G-05 | W0, W1 |
| R-12 | "I want the possibility to create folders inside of workspaces and create in them resources also" | Folders, five levels deep, that are only places: no access, no connection, no approval | FR-WSP-12 to FR-WSP-14 | US-155 | B-02, B-03, B-04 | W1 |
| R-13 | Asked: whether each resource has its own configuration window | Each type has its own creation page and its own editor; Settings is the last section of every editor | FR-WSP-11 | US-151, US-030, US-090, US-160 | B-09, B-20, B-30, B-40, B-50, B-60 | W1, W3, W4 |
| R-14 | "Is the ontology builder only inside the ontology resource?" | Yes: the canvas, the proposal bar and the proposals of a model exist only in the editor of an ontology | FR-MOD-16 | US-151 | B-10 | W1 |
| R-15 | "I want to remove the principle of a company, entities can be created directly without having to link to an initial company" | No company object and no company cell; a concept is created directly in a domain product; a concept can have no parent | FR-MOD-13 | US-025, US-151 | B-10 | W0, W1 |
| R-16 | Three interfaces: Build, Use, Govern — replaced by R-112: one shell and eight areas | One application; each person sees the areas their roles open | Requirements section 2 | US-001 | The shell | W0 |
| R-17 | An item uses another only with the approval of its owner | Connections, asked from either end, approved by the owner of what is connected to; the connection map | FR-WSP-05 to FR-WSP-07 | US-152 | B-19, G-02, G-04 | W1 |
| R-18 | "I want all the app only in english" | Every screen, message, email, export, help article and answer in English; knowledge material in another language is read and what Ontaix writes from it is in English | NFR-UXA-03, FR-CAP-11, D-131 | US-001 | Every page | W0 |

## 3. Knowledge and the ontology

| # | The request | How it is delivered | Requirements | Stories | Pages | Wave |
|---|---|---|---|---|---|---|
| R-20 | "I want to rename it to knowledge, it's a resource that allows you to upload a transcript to it, and it will digest it and put it in the right format to be used by ontologies and to generate all the business concept in the ontology connected to it" | A knowledge item receives transcripts, recordings and documents, digests them into statements with their evidence, and gives each connected ontology its proposals | FR-KNW-01 to FR-KNW-10, FR-CAP-05 to FR-CAP-10, FR-CAP-14 | US-011 to US-017 | B-20 to B-23, B-10 | W2 |
| R-21 | "When you hover over a business concept, do the information show in details in some sort of tables and can we update them?" | The panel of the concept in a card beside it; the inspector with every section of a concept, each open; a change made there is a proposal for the owner | FR-MOD-06, FR-MOD-07, FR-MOD-02 | US-020, US-021 | B-10 | W0 |
| R-22 | The model grows live while people speak, type or upload | Capture by sentence and by voice on the canvas; cells born by division; proposals that arrive while knowledge is read | FR-CAP-01, FR-CAP-02, FR-MOD-08 | US-010, US-025, US-015 | B-10 | W0, W2 |
| R-23 | Every change is approved by a person, with its evidence | Proposals; the owner approves; a Governor for sensitive changes; four eyes as a policy; one action when the author is the owner | FR-MOD-02 to FR-MOD-05 | US-022 | B-10, G-02 | W0 |
| R-24 | "The builder won't approve his development in the model, only if someone else applies changes, right?" | An Owner approves in the same click a change he composed himself. A Builder who is not an Owner approves nothing. What a model drafts, even from his own sentence, waits for his approval in Changes. Sensitive changes need a Governor as well | FR-MOD-02 to FR-MOD-05 | US-022 | B-10, G-02 | W0 |

## 4. Data

| # | The request | How it is delivered | Requirements | Stories | Pages | Wave |
|---|---|---|---|---|---|---|
| R-30 | "Do we need to bind each business concept with a data source separately?" | No: one discovery run proposes the bindings of every concept; those that passed their checks are approved in one action | FR-DAT-06 to FR-DAT-08 | US-032, US-033 | B-11, B-12 | W1 |
| R-31 | "Can an ontology link to multiple data source" | Yes: an ontology is connected to as many data sources as it needs, and different concepts come from different data sources | FR-WSP-05, FR-DAT-06 | US-032 | B-11, B-19 | W1 |
| R-32 | "Can a business concept link to multiple data sources?", then: "let's not do it in the first version" | In version 1 a concept takes its data from one table or view of one data source. Properties from a second data source come after | FR-DAT-06; FR-DAT-20 (Later) | US-033 | B-11 | After version 1 (D-086) |

## 5. Business logic

| # | The request | How it is delivered | Requirements | Stories | Pages | Wave |
|---|---|---|---|---|---|---|
| R-40 | Of the section then named Rules and numbers: "we need to call it something else, it's not clear". His choice: "Business logic" | The section is named Business logic, with two tabs, Metrics and Rules; a figure with one agreed definition is a metric everywhere | FR-RUL-01 to FR-RUL-10, FR-MET-01 to FR-MET-08 | US-050 to US-053, US-060 to US-062 | B-14, B-15, B-16 | W2, W3, W6 |

## 6. Apps and business users

| # | The request | How it is delivered | Requirements | Stories | Pages | Wave |
|---|---|---|---|---|---|---|
| R-50 | "I don't want a report, I want something connected to an ontology for people to use, and the possibility to connect to multiple ontologies" | An app, connected to one ontology or several; one question can cross them through the concepts they share | FR-APP-01, FR-APP-03, FR-APP-07 | US-160, US-164 | B-50, B-51, U-02 | W3 |
| R-51 | "I want it like a Power BI report, once it's published, people can use it in the front end for business users" | A draft and a published version; a preview as a member; publishing to groups; Use opens on the apps of the person | FR-APP-02, FR-APP-04 to FR-APP-06, FR-USE-01 | US-161, US-162, US-163 | B-51, U-01 | W3 |
| R-52 | "How is the end user gonna use all of this" | Inside an app: Ask with the definition behind each answer, the certified metrics, the agents, the decisions that wait, the meaning of the words; at a desk or on a phone | FR-ASK-01 to FR-ASK-08, FR-ASK-10, FR-ASK-12, FR-USE-01 to FR-USE-08 | US-080 to US-087, US-097, US-100 | U-01 to U-08 | W3 to W5 |
| R-53 | "I don't want to see Teams or Copilot in the app" | No surface, no bot and no channel of either, in any interface | FR-AGT-06 | US-102 | G-19 | W5 |

## 7. Agents

| # | The request | How it is delivered | Requirements | Stories | Pages | Wave |
|---|---|---|---|---|---|---|
| R-60 | Personal agents, proposed to him as small agents that watch a figure or send a summary each morning: "I want this" | A business user creates a small agent for themself inside an app. It reads what that person sees, tells only that person, and runs without a language model | FR-PAG-01 to FR-PAG-12 | US-170 to US-173 | U-05, U-09, U-10 | W6 |
| R-61 | "What do you think is better, builders build the agents, or end users?" | Both, each in its place: a builder sets up an agent of the team under a contract that the owner registers; a business user creates personal agents | FR-AGT-01 to FR-AGT-10, FR-AGT-13 | US-090, US-091, US-094 to US-097 | B-40, B-41, U-05 | W4 |
| R-62 | The agents of every platform governed in one place | One registry, one contract, one audit trail and one cost view for every agent that reads through the gateway; the product says what it does not see | FR-AGT-11, FR-AGT-12, FR-GOV-05, FR-GOV-06 | US-092, US-093, US-133 | B-40, B-41, G-10, G-15 | W4, W5 |
| R-63 | People keep the decisions that matter | An action in the mode "Requires approval" waits for a named approver, survives a restart and is executed once | FR-AGT-05, FR-USE-04, FR-USE-05 | US-100, US-101 | U-06, U-07, G-12 | W5 |

## 8. The scenario

| # | The request | How it is delivered | Requirements | Stories | Pages | Wave |
|---|---|---|---|---|---|---|
| R-70 | "I want to see every window in the right order in order to execute a full scenario": from the first connection to a published app, then the end user | The first day in thirty steps, with a picture of each screen; the first steps on the empty Workspaces page; the same scenario as a nightly test | FR-WSP-16, NFR-UXA-05 | US-156 | B-01 and every page of `docs/10-the-first-day.md` | W3; steps 28 and 30 in W6 |
| R-71 | The process as observed and the recommendations must add value | The first month: an agent of the team, a decision, a recommendation accepted and measured against a certified metric, the value report | FR-PRO-03, FR-PRO-04, FR-REC-01 to FR-REC-08 | US-071, US-110 to US-113, US-125 | B-71, G-13, G-03 | W4, W6 |

## 8a. Items, states and actions (2 and 3 December 2026)

| # | The request | How it is delivered | Requirements | Stories | Pages | Wave |
|---|---|---|---|---|---|---|
| R-97 | A process as a resource of its own, on top of an ontology | Process is a type of item: the map of the transitions between states, designed and observed, with a process owner | FR-PRO-01 to FR-PRO-08 | US-070 to US-072 | B-70, B-71 | W4 |
| R-98 | No workflow resource: "it overlaps with process" | An automation built in another tool is registered like an agent built elsewhere; Ontaix has no workflow item | FR-AGT-17 | US-093 | B-40, B-41 | W5 |
| R-99 | "Add action" | Action is a type of item of version 1: the one path by which a client system is changed, on one record, under conditions, with approval by default | FR-ACT-01 to FR-ACT-11, FR-GTW-05 | US-103 to US-106 | B-80, B-81, U-06, U-11, G-14 | W5 |
| R-100 | "A dataflow and dataset as an output then plug it into an ontology, something like Fabric or Palantir"; a dataset with "a live connection to a data source" or connected "to a preloaded dataflow", whose logic is "coded in JSON like Data Factory" | Data source and Dataset in version 1, the dataset live; Dataflow and the loaded dataset in version 1.1; every item has a JSON definition | FR-DST-01 to FR-DST-07, FR-DFL-01 to FR-DFL-08, FR-WSP-20 | US-180, US-181, US-190 to US-192 | B-32, B-33, B-34, B-35 | W1, W9 |
| R-101 | "A very comprehensive interface when we're gonna configure and create each resource. Same thing that we did when build an ontology. Something interactive and visual and very UI UX friendly" | One editor pattern for the nine types: the item as a picture, one inspector, one bar | FR-WSP-19 | US-158 | B-10, B-31, B-33, B-41, B-71, B-81 | W1 |
| R-102 | Knowledge: "see the transcript as it is, and the digested and structured output", "interact with it through a chat", "always ask for my permission before applying", "keep all the different versions", "the output of the knowledge always to be the version that is selected, and by default that's the last version" | Two linked panes; changes asked in the bar, shown before and after, applied only with Apply; every version kept; one version in use | FR-KNW-11 to FR-KNW-16 | US-018, US-019, US-182 | B-22, B-24 | W2 |
| R-103 | "Aligned between Nvidia and Palantir, for example in a process, the concept should have a state, and triggers" | States and transitions in the model; triggers in the contract of an agent; a process step is a transition | FR-MOD-23 to FR-MOD-26, FR-AGT-16 | US-028, US-029, US-099 | B-10, B-11, B-41, B-71 | W2, W4 |
| R-104 | "Compare between Ontaix, Nvidia, Palantir and Apollo and take the best from each one to make sure it's a scalable platform and can be integrated with anything" | One door out: the gateway for agents and applications. Actions by REST API or signed webhook. One door in for data. One definition per item, with export and import. Meaning never names a table; no code per client | FR-GTW-08, FR-GTW-09, FR-ACT-02, FR-DAT-02, FR-WSP-20, FR-WSP-21, NFR-PRT-05, NFR-PRT-06, NFR-PRF-05 | US-107, US-159, US-029 | B-62 | W1, W2, W5 |
| R-105 | "Can the solution be linked to a Git" | A workspace is linked to a Git repository: definitions committed from Ontaix in version 1; changes from the repository as proposals in version 1.1 | FR-WSP-22, FR-WSP-23 | US-174, US-193 | B-61 | W6, W9 |

## 8b. Since the seventh issue (3 to 17 December 2026)

| # | The request | How it is delivered | Requirements | Stories | Pages | Wave |
|---|---|---|---|---|---|---|
| R-112 | "I don't like the build, govern, use navigation. I want it to be much more professional", "looking like a real platform, a full platform. Use Fabric as an example and other known platforms" | One shell for everyone and a rail of eight areas shown by role: Home, Inbox, Workspaces, Catalog, Apps, Monitor, Governance, Admin portal (D-156). The names wait for his word | FR-WSP-25, FR-USE-10 | US-001, US-194 | H-01 | W0, W1 |
| R-113 | "I want to be able to see the process on the ontology concepts if I select it" | Show on the model: the life of each concept a process follows, the roles, the triggers on the relationships (D-157) | FR-PRO-09 | US-196 | B-10 | W4 |
| R-114 | "Do I still see the tables with the properties and everything when I click on a concept?", "all the info of that business concept, rules, etc" | The panel of a concept, every section open: properties, data, relationships, states, rules, metrics, used by, history, evidence (D-188) | FR-MOD-06 | US-020 | B-10 | W0 |
| R-115 | "I want to see the panel besides the concept when I hover over it" | The same panel in a card beside the concept, for reading (D-188) | FR-MOD-07 | US-021 | B-10 | W0 |
| R-116 | "Improve the process experience", "when I describe a process I can see it clearly on the ontology with the states and action that will trigger a state to the other" | The process view: each concept on its line, its states, its steps, and under each step the action, the rules and the agent (D-189) | FR-PRO-11 | US-198 | B-71 | W4 |
| R-117 | "How does the switch happen between the ontology and the focus on the process?", "I want to see the transition between ontology and process" | One switch, Model or Process, on one canvas; the concepts travel to their place; the motion kept in `design/motion/` (D-158) | FR-PRO-10 | US-197 | B-10, B-71 | W4 |
| R-118 | "How do I switch from a process to another in the same ontology" | The list of processes, first control of the toolbar (D-195) | FR-PRO-08 | US-199 | B-71 | W4 |
| R-119 | "Make it very professional like a real platform, remove what doesn't make sense and make sure that everything has value and related to the app. I don't want random wording or random numbers and functionalities" | An element stays only if a requirement defines it; a word is the product's word; a figure is named where it stands (D-189, D-192) | FR-PRO-11 | US-198 | B-71 | W4 |
| R-120 | "I want to be able to see multiple process in the same ontology, and how a process can trigger another", "clear and explain the train of thought of the process" | Several processes shown at once; a trigger from a state of one concept to a step of another; the steps in order (D-191, D-195) | FR-PRO-12, FR-MOD-25 | US-199 | B-10, B-71 | W4 |
| R-121 | "I want to be able to update everything manually also, ontology, concepts, process, everything coherent in this case" | What can be read can be changed where it is read: on the picture, in the inspector or in the bar; one verb, Propose; the impact shown before a rename or a delete (D-193) | FR-WSP-19, FR-MOD-11 | US-158, US-200 | B-10 | W1 |
| R-122 | "What if we added a step with the state to make it more clear" | A step is a transition with a name, a verb; it stands on the arrow that leads to its state (D-190) | FR-MOD-25 | US-198 | B-71 | W4 |
| R-123 | "Can the process be generated from the knowledge like the ontology" | New process, Start from: Knowledge; the steps come from the statements of type process step | FR-PRO-02 | US-070 | B-70 | W4 |
| R-124 | "It doesn't look professional", "something crystal clear, professional and very UI UX friendly, and it integrates perfectly with how we built the ontology design with the cells" | The process view is drawn with the parts of the ontology: the cell of a concept, a thin line, one shape for each kind (D-189) | FR-PRO-11 | US-198 | B-71 | W4 |
| R-125 | "What are the numbers, they're confusing", "make sure everything how it's shown and how it's read is clear and doesn't bring confusion" | One kind of figure on the map, with its unit; the others come one at a time with the Metric control (D-192) | FR-PRO-04, FR-PRO-11 | US-198 | B-71 | W4 |
| R-126 | "When I hover over a concept or a step in a process, I want a + sign to appear then I can choose" | One "+" on the element pointed at, with one menu of what can be added there (D-194) | FR-MOD-28 | US-200, US-198 | B-10, B-71 | W1, W4 |
| R-127 | "Only the concepts that are related to the processes selected", "I don't want a business concept to turn into a person", "keep the same shape", "a clear view of how the resources are related with each other and what everyone does" | Only the concepts of the selected processes; a concept is a sphere everywhere, a role included; one shape for each kind (D-189) | FR-PRO-11 | US-198 | B-71 | W4 |
| R-128 | "When we switch to process view everything rearrange in a way that the reading becomes much more clearer", "I'm seeing duplicates in buyer and supplier" | The view rearranges itself in lines read from left to right; each concept is drawn once (D-189) | FR-PRO-10, FR-PRO-11 | US-197, US-198 | B-71 | W4 |
| R-129 | The process view "is perfect. Now I want to see how it looks on the ontology view when I show multiple processes" | Several processes checked in Show: each life with the name and the status of its process (D-157, D-195) | FR-PRO-09, FR-PRO-12 | US-196, US-199 | B-10 | W4 |
| R-130 | "Okay for the export, I want it to be an open standard" | The ontology of a Live release exported as OWL 2 in one Turtle file (D-159) | FR-WSP-24 | US-195 | B-18 | W1 |
| R-131 | "I want something that will really differentiate us", "do you think I should add also created everything from data?", then "yes both" | The check of what people said against the data, with an owner who resolves each gap (D-160, D-163); an ontology, a process and metrics proposed from data (D-161) | FR-KNW-24, FR-MOD-27, FR-VAL-08, FR-DAT-22, FR-DAT-19, FR-PRO-02 | US-204, US-205, US-206, US-201, US-202, US-203 | B-22, B-27, B-09, B-70, B-14 | W1, W2, W4, W6 |
| R-132 | "Show me a full example of lineage in the platform", "how is the process, the agent and the action are linked together?" | Lineage from a sentence and a column to the step, the action, the agent, the app, the approvers and the target system; the connection map with every connection (D-162) | FR-DAT-10, FR-GOV-04 | US-035, US-152 | G-07, G-04 | W1 |
| R-133 | "I want the breakdown of documents and transcripts to ontology, process and agent usage according to rules and everything in the app extremely precise" | A statement holds one fact with fixed parts and their origin; a missing part is a question, never a guess; confidence computed from four checks; nothing reaches an agent before approval and release (D-165 to D-169) | FR-KNW-18, FR-KNW-19, FR-KNW-20, FR-KNW-22 | US-208, US-210 | B-22 | W2 |
| R-134 | "I want to be able to see the original document/transcript, then how it's broken down and summarized and prepared to be ingested by the ontology, process or other resources" | Material, Statements, Summary, in this order: the file as received with the result of each sentence, the statements with their parts, what is prepared for each item (D-164) | FR-KNW-17, FR-KNW-21 | US-207, US-209 | B-21, B-22, B-25 | W2 |
| R-135 | "Make sure everything is very professional in the look, wording, no useless functionalities these are some of my design principles" | The audit of every screen against the wording standard; the controls with no result of their own removed (D-170, D-171) | NFR-UXA-03 | US-001 | — | W0 |
| R-136 | "I want a switch off in the admin portal" | Animations: one switch, Admin portal › Organization › Features; no setting in the profile (D-172) | FR-ADM-01 | US-006 | G-19 | W1 |
| R-137 | "I want to make sure that what we retrieve from the transcript is only related to the workshop. Any side talk or rubbish will be filtered" | A knowledge item has a Topic; each sentence is Used, No fact or Off topic; statements come from sentences on topic only; the filter can be read sentence by sentence (D-173) | FR-KNW-23, FR-KNW-01 | US-207, US-011 | B-20, B-21 | W2 |
| R-138 | "Am I gonna be able to deploy an agent on top of the ontology and the processes? And can it be integrated with external agents from for example Copilot Studio" | Yes to both in version 1: agents built in Ontaix under a contract; agents built elsewhere through the gateway, with the grant each platform needs (D-174, D-175) | FR-AGT-11, FR-GTW-02 | US-090, US-093 | B-40, B-41 | W4, W5 |
| R-139 | "Agent to agent is a very good idea for version 1", then "keep both" | An agent sends a task to another agent in both directions, named in the contract with a mode, with no more rights than both contracts allow; an agent built elsewhere is created from its agent card (D-176 to D-187) | FR-AGT-18, FR-AGT-19, FR-GTW-10, FR-GTW-11 | US-211, US-212, US-213, US-214 | B-40, B-41 | W5 |
| R-140 | "I'm not seeing that you're gonna use Nvidia for this"; replaced only with his approval: "the second" | The owner delegated the choice on 19 December 2026 after T-001. [ADR 0008](adr/0008-engine-adapter-and-trial.md) selects native and keeps NVIDIA for comparison. Further engine changes need owner approval (D-186, L-124). | NFR-PRT-02 | US-141 | — | W0 |
| R-141 | "I want to see every possible window", "show me all the windows, painted and unpainted and updated with the latest changes" | Every window is drawn: 183 screens in `design/screens/`, in the order of the rail, with their list | NFR-UXA-03 | — | — | W0 |

## 9. Design and experience

The owner's design principles are section 0 of `docs/03-ux-specification.md`, numbered P1 to P28.
The lines below tie his words to them.

| # | The request | Principle | Enforced by | Stories |
|---|---|---|---|---|
| R-80 | "Everything is crystal clear from a UI UX perspective. I don't want the users to be confused with the windows, boxes and functionalities" | P1 | NFR-UXA-01; the UX reviewer, who can block any screen | US-001, and the definition of done of every story |
| R-81 | "Clear separation between the windows if needed (only if needed)" | P2 | UX specification section 5; decisions D-087 and D-088 | US-020, US-030, US-090, US-160 |
| R-82 | "A real app, nothing that gives the hint that this is a demo" | P3 | UX specification section 12; the suite "A real product" | US-001, US-025, US-156 |
| R-83 | "Everything realistic, nothing invented" | P4 | Rules S1 and S6; decision D-093; the definition of done, point 8 | Every story |
| R-84 | "Everything is functional and bug free" | P5 | The test plan: the six proofs, the gates, a test for every defect | US-147 |
| R-85 | "Every window has a value. I don't want anything that's not related to the usage of the whole platform" | P6 | The audit of every window (D-087 to D-092); a story and a purpose for every page (D-099) | Every story |
| R-86 | "A very firm and deep web research of other apps", "very user friendly and professional at the same time" | P17 | UX specification sections 1 and 15; `docs/09-how-it-works-and-components.md` | — |
| R-87 | "You know my design principles" | P7 to P11, P19 | UX specification sections 0, 2.1 and 2.2; the suites "Design system" and "Canvas" | US-001, US-020, US-021, US-025 |
| R-88 | "Just like Power BI" | P12 | UX specification section 4 | US-150, US-151, US-162, US-163 |
| R-89 | "Make the whole app mobile adapted" | P13 | FR-USE-08, NFR-UXA-04; screenshots at 360 px | US-100, US-163 |
| R-106 | "I want everything to be coherent and related to the platform. I don't want any useless functionalities or functionalities that will confuse the user. I want it to be very straightforward and adding value in each step" | P21 | Decision D-149; UX specification section 14 | Every story |
| R-107 | "Everything, the functionalities, the wordings, everything to seem very professional like a real app"; "much more professional names for everything, for example property instead of column attribute"; "do a deep web research to check on the format and the wording" | P22 | UX specification section 10; decisions D-150 and D-152; the suite "Wording and format" | Every story |
| R-108 | "I want the real product, and I want to create everything from scratch": no named company "to begin with" | P23 | Decision D-153; UX specification sections 8.26 and 12; the suite "A real product" | US-007, US-140, US-156 |
| R-111 | A person field shows the person who validated; the first user is not necessarily the owner (3 December 2026) | P22 | UX specification section 10.2, R10; decision D-155; the suite "Wording and format" | Every story |

## 10. How it is built and delivered

| # | The request | How it is delivered |
|---|---|---|
| R-90 | The whole product is built by AI agents from VS Code; decisions are taken without questions and logged | The launch prompt and the resume prompt; `docs/07-decisions-and-assumptions.md`; the owner is contacted only for a sign-in, a spend above budget, a change of scope, a name or a blocked gate |
| R-91 | "Produce to me every document all over again that I'm gonna reuse from VS Code" | This kit, complete at each issue, with its version in `README.md` |
| R-92 | "In the user stories, do you have everything that I asked from you?" | Decision D-098, then this register |
| R-93 | "Everything written and ready to be developed", "I don't want you to miss anything", "coherent and adding value" | Decisions D-099 to D-111; the cross-check that fails when a requirement, a page or a story stands alone |
| R-94 | "Audit everything that you have produced against everything that we agreed on", "make sure that everything is there for a reason, no useless functionalities", "very professional, in the writing, in the look", "very mature like Power BI but in the world of ontologies, agents and AI" | Decisions D-112 to D-130: security made exact (FR-MET-08, FR-APP-06, FR-ASK-05, FR-AUD-01, FR-GTW-02, NFR-SEC-03); eight requirements added and SCIM brought into version 1 (FR-DAT-21, FR-MOD-22, FR-WSP-18, FR-USE-09, FR-ACC-08 to FR-ACC-10, FR-GOV-08, FR-AGT-15); the translations of the model added, then moved to Later by D-131; the export in the Apache Ossie format moved to Later; UX specification sections 3 and 10; stories US-008, US-009, US-027, US-088, US-089, US-098, US-135, US-149, US-157; the 49 windows redrawn |
| R-95 | "Recheck and make sure that we are covering everything", "cover all the gaps, in every sense", "audit it to make sure everything has value and coherent" | Decision D-133: Forgot password and session limits, the privacy notice and the terms of use, Help with Contact support and About Ontaix, cookies, the software bill of materials, sub-processors, the incident runbook, mail authentication, the export of an organization; the cross-check of the kit now verifies every reference to a section of another document; one name for the operator's portal |
| R-96 | Nothing may indicate which tool designed the product (3 December 2026) | Decision D-134: `AGENTS.md` section 6; the launch and resume prompts; the cross-check of the kit, which fails when such a name comes back |
| R-109 | Dataflow in version 1.1, right after the pilot starts (3 December 2026) | Decision D-139; wave 9 of the delivery plan |
| R-110 | "Playback to me my full vision" (3 December 2026) | `docs/00-vision.md`, brought to the nine types of item in this issue |

## 11. After version 1

| What | Why it waits | Decided by |
|---|---|---|
| Properties of one concept taken from a second data source | "Let's not do it in the first version" | The owner, D-086 |
| Starting an ontology from domain templates; answers compared with and without the model, in the product; the pages Platforms and Appearance | His audit of every window for its value | The owner, D-090 |
| Dataflows and loaded datasets; changes brought back from the Git repository | Version 1.1, wave 9 | The owner, D-139 and D-151 |
| A library of templates that carries a domain product, without data, from one client to the next | Definitions are exported and imported in version 1; the library comes after | D-078, D-147 |
| Other data source engines, API data sources, streaming data sources; the semantic models of BI tools other than Power BI as a data source | The perimeter of version 1 | Vision section 7 |
| Importing the inventory of other agent registries; control inside other platforms | Version 1 governs what passes through the gateway | Vision section 7 |
| Free-design pages in apps; a live connection for BI tools | An app is made of Ask, Metrics, agents, decisions and the model | Vision section 7 |
| Personal agents that act or that are shared; moving an item between workspaces | Recorded so that version 1 does not block them | Requirements section 7 |
| SAML single sign-on; streaming the audit log to a SIEM | OpenID Connect and the export of the audit log cover version 1 | D-120 |
| The export of the certified metrics in the Apache Ossie format | The format has no release yet | D-123 |
| A relay installed at the client; installation in a client's own cloud | Version 1 is hosted by the owner | Vision section 7 |

Moving one of these into version 1 is a change of scope: the owner says so, and the delivery plan
is revised before any work starts.

## 12. What waits for the owner's word

| What | When | Where it is recorded |
|---|---|---|
| The route for language models in the EU data zone, if the trial finds no deployment that passes | Wave 0 | Assumption A-026, trial T-006 |
| The production spend | Before wave 7 | Delivery plan section 6 |
| The terms of use, the privacy notice and the data processing agreement, written with his legal adviser, and the support address | Before the pilot | FR-ADM-05, FR-ADM-06 |
| The pilot client | Before wave 8 | Delivery plan section 6 |
| The penetration test and the legal review of the EU AI Act, both ordered outside | The test by week 26; the review before the pilot | Assumptions A-023 and A-027 |
| Any future change to the selected native engine | Before replacement or reduction | D-186, L-124, ADR 0008 |
| The names in use: the eight areas of the rail and Home; the sections Conformance and Summary; the word "records" under a state; a group "Suggested" in the "+" menu | Any time | Assumption A-054; decisions D-156, D-163, D-164, D-192, D-194 |
| Other names for the people shown on the screens, if he wants them | Any time | Assumption A-050 |
| A section "What drives it" on the page of a metric: the transitions of a process, the rules and the recommendations that touch it. Offered on 2026-11-25 and not decided; it is new scope | Any time | This line |
