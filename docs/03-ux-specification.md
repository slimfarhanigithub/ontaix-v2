# Ontaix V2 — UX specification

The owner's rule: crystal clear, friendly and professional. Nobody is lost between windows, boxes
and functions. Separation exists only where it is needed. Nothing hints at a demo.

This document is the contract for the Studio. The UX designer turns it into `docs/ui-contract.md`
(exact identifiers, labels and texts) in wave 0; the screenshot suite then enforces it.

## 0. The owner's design principles

These are the owner's own rules. Words between quotation marks are his, with their spelling
corrected and nothing else changed. They outrank the taste of whoever builds a page, and each one
names where it is enforced, so that a review can check it.

| # | The owner's rule | What it means in the product | Where it is enforced |
|---|---|---|---|
| P1 | "Crystal clear from a UI UX perspective. I don't want the users to be confused with the windows, boxes and functionalities." | One place for each thing: navigation on the left, the work in the centre, one inspector on the right. One name per thing. Every page says what it is for. | Rules U1 to U6; sections 3 to 6; the first-use walk of section 14 |
| P2 | "Clear separation between the windows if needed (only if needed)." | A job gets a page of its own only when it has its own object, its own states or more than one section. Everything else stays in the inspector. No step repeats what the steps before it showed. | Section 5; decisions D-087 and D-088 |
| P3 | "A real app, nothing that gives the hint that this is a demo." | A new organization is empty. No sample, no seeded figure, no starter vocabulary, no demo animation, no control without a working server side. | Section 12; rule S1; the suite "A real product" of the test plan |
| P4 | "Everything realistic, nothing invented." | Every figure is computed and opens its query. The product says what it cannot do. A picture adds no feature of its own. | Rules S1 and S6; decision D-093 |
| P5 | "Everything is functional and bug free." | A page ships with its server side or not at all. Every acceptance criterion is a test on real databases. Every defect becomes a permanent test. | Test plan sections 1, 4 and 6 |
| P6 | "Every window has a value. I don't want anything that's not related to the usage of the whole platform." | Each page states its purpose and its one main action (section 7). Each story says what it brings. A section with nothing to show is absent. | Section 7; `docs/02-user-stories.md`; `docs/11-owner-requests.md` |
| P7 | The model is alive on the canvas: it grows while people speak, cells divide, relationships are directed and carry their action. | The canvas of v1, carried as code and drawn as section 2.1 says. | Section 2.1; FR-MOD-08; FR-CAP-02 |
| P8 | The Studio of v1 is the visual contract: its colours, its fonts, its shapes, its motion. "Leave only light mode, no dark mode." | The tokens and the design system of v1, unchanged. Only the layout changes (section 13). | Section 2; the token tests of v1 |
| P9 | The do-not rules: each one was rejected by the owner while v1 was built. | Section 2.2 states them in the words of V2. | The screenshot suite; the checklist of section 14 |
| P10 | The information of a business concept shows beside it when it is pointed at, in full when it is selected, and it can be updated. | The panel of the concept in a card beside it. The inspector with every section of a concept, each open. A change made there is a proposal for the owner. | Sections 5 and 8.1; FR-MOD-06, FR-MOD-07 |
| P11 | Of a row of small buttons: "it's overcrowded". "Make sure there's the three dots only with all the options." | An object shows at most one primary action and two secondary ones. The rest is in one ⋯ menu. | Sections 3 and 6 |
| P12 | "Just like Power BI." | Workspaces, items, folders, apps published to groups, and one experience per audience. | Section 4; rule U1 |
| P13 | "Make the whole app mobile adapted." | Every action of an app, of Home and of the Inbox at a width of 360 px. The other areas work one region at a time below 900 px. | Section 3; FR-USE-08; NFR-UXA-04 |
| P14 | "I want all the app only in English." | Every screen, message, email, export, help article and answer is in English. | Section 10; NFR-UXA-03; FR-CAP-11; decision D-131 |
| P15 | "I don't want to see Teams or Copilot in the app." | No surface, no bot and no channel of either. | Section 4.2; decision D-079 |
| P16 | The standard words of the market, and no invented term. | The glossary of `docs/00-vision.md`. One name per thing. | Section 10; rule U6 |
| P17 | "Very user friendly and professional at the same time", after "a very firm and deep web research of other apps". | The ten rules of section 1, each with the product it was learned from. | Sections 1 and 15 |
| P18 | "A very solid app", "something that a client can use it on his production environment". | The six rules S1 to S6, the protection of the client's data source, releases, the audit chain. | `AGENTS.md` section 1; the test plan |
| P19 | A product of its own, with an interface that owes nothing to Apollo's. | Ideas are taken from Apollo's documents; no layout, component or wording is. | `docs/08-carry-over-from-ontaix-v1.md` section 2 |
| P20 | "A very comprehensive interface when we're gonna configure and create each resource. Same thing that we did when build an ontology. Something interactive and visual." | One editor pattern for every type of item: the item as a picture, one inspector, one bar. | Sections 4.1 and 8.20; FR-WSP-19 |
| P21 | "I want everything to be coherent and related to the platform. I don't want any useless functionalities or functionalities that will confuse the user. I want it to be very straightforward and adding value in each step." | One place per thing. A page, a section or a field that brings nothing to the person who opens it is removed. | Sections 4.1, 6 and 14 |
| P22 | "Everything, the functionalities, the wordings, everything to seem very professional like a real app", "much more professional names for everything, for example property instead of column attribute". | The market's words, and the wording and format standard of section 10 on every screen. | Section 10; vision glossary |
| P23 | The product starts empty: "I want to create everything from scratch", with no company "to begin with". | No organization, person, workspace or item is seeded. The screens name no company. | Section 12; D-153 |
| P24 | "Looking like a real platform, a full platform", with one navigation in place of the three interfaces. | One shell for everyone: a rail of areas, a panel for the second level, the work area, one inspector. | Sections 3 and 4; decision D-156 |
| P25 | "I want to be able to update everything manually also, ontology, concepts, process, everything coherent in this case." | What can be read can be changed where it is read: on the picture, in the inspector or in the bar. Every way ends in the same proposal. | Sections 8.1 and 8.2; FR-WSP-19; decisions D-193 and D-194 |
| P26 | "I don't want a business concept to turn into a person", "keep the same shape", "a clear view of how the resources are related with each other and what everyone does". | A concept is a sphere everywhere, and is drawn once. One shape for each kind: state, step, action, rule, agent, trigger, deviation. | Sections 2.1 and 8.2; decision D-189 |
| P27 | "What are the numbers, they're confusing", "make sure everything how it's shown and how it's read is clear and doesn't bring confusion". | One kind of figure at a time, always with its unit. A word says what a thing is. | Sections 8.2 and 10; decision D-192 |
| P28 | The breakdown of a transcript "extremely precise", read from "the original" to what is "prepared to be ingested", with "any side talk or rubbish" filtered. | A fixed path, Material, Statements, Summary. Every sentence has a result, every statement its parts and its checks, and a missing part is a question. | Section 8.8; decisions D-164 to D-173 |
A page that breaks one of these rules is not finished, whatever else it does well.

## 1. Ten rules

| # | Rule | Why |
|---|---|---|
| U1 | **One shell, and each person sees their areas**: a business user sees Home, Inbox and Apps; a builder adds Workspaces, Catalog and Monitor; owners, governors and administrators add theirs. | Products that serve builders and business users give each what they need and nothing else, and the platforms of the market open on workspaces with a rail of nouns (for example Databricks Genie's separate experiences for business users, data teams and developers; Palantir's Object Explorer for less technical users beside Ontology Manager). |
| U2 | **Fixed regions, nothing floating over the work.** Navigation left, work centre, one inspector right. | Figma shipped floating panels in its 2024 redesign, learned in its open beta that they slowed people down, and returned to fixed panels. Its toolbars stayed floating. |
| U3 | **Panel for a quick look, page for a long job, dialog only to confirm.** | Design-system guidance (Carbon, Nielsen Norman Group): dialogs suit short tasks and critical confirmations, never a page's worth of content. |
| U4 | **Little first, more on request.** Each screen opens with what most people need. | Staged disclosure is the first remedy for clutter in complex applications (Nielsen Norman Group). |
| U5 | **Every state is designed**: empty, loading, partial, error, no permission, no data behind it. | An empty page must say what is missing and how to begin (PatternFly, Nielsen Norman Group). |
| U6 | **One name per thing**, everywhere. | Consistency is what makes a large product learnable. |
| U7 | **A visible mark on what a person approved**: Certified, Approved, Live. | People act on results they can tell are verified (Databricks Genie's "Trusted" answers; Snowflake verified queries). |
| U8 | **The system always says what it is doing** and what it cannot do. | Long jobs and refusals are normal here; silence reads as failure. |
| U9 | **Start from a sentence and a template**, then review the structured result. | The leading agent builders (Zapier Agents, Salesforce Agentforce) start from plain language; ours then shows the contract. |
| U10 | **Quiet chrome, the work in front.** Navigation and frames recede; content carries the weight. | Dense professional tools stay calm by dimming what only helps orientation (Linear's latest design refresh). |

Sources consulted on 2026-11-25 are listed in section 15.

## 2. Visual language

Carried over from Ontaix v1 without change: `apps/studio/src/design/tokens.css` and
`docs/design-system.md` (in `docs/v1/` after the carry-over, then promoted to `docs/`). Where this
section and the tokens disagree, the tokens win.

- One theme: warm-stone light. No dark mode, no theme switch.
- Colour meanings are fixed in the chrome. Crimson (`--accent`): the brand, what is selected, the
  primary action of a page. Gold (`--human`): a person's approval — Approve, Validate, Certify,
  Go Live — and what waits for one. Blue (`--link`): links, the focus ring, and what a machine
  produced — agents, generated content, recommendations. Green and red: pass and fail. Colour never
  carries meaning alone; a label or an icon accompanies it.
- On the canvas and in charts, the nine categorical colours of the design system identify domain
  products and series, in its order: crimson, blue, green, gold, grey, violet, teal, orange,
  olive. There a colour names a domain product and says nothing else. A new domain product takes
  the first of the nine that its ontology does not use; its owner can choose another (FR-MOD-12).
- Typography: Hanken Grotesk for every text and for the labels of the canvas; IBM Plex Mono for
  identifiers, hashes, column paths, queries and timestamps; Source Serif 4 stays in the tokens
  for rare editorial accents and receives no new use. A column of figures uses the tabular
  numerals of the text face, so that digits never shift.
- Shape: the 14 px house radius on cards and panels; smaller steps for inputs and buttons; round
  chips. Surfaces are separated by hairlines, not by shadows: a shadow belongs to what floats — a
  dialog, a menu, a popover, a toast.
- Motion: the entrances of the design system, and the canvas's own motion. Under "reduce motion",
  and when the Animations switch of the organization is off, cells are placed directly.
- A click that has to wait shows the small spinner on its button after 250 ms, and the button is
  disabled until the answer comes (v1 rule).

### 2.1 The canvas

The canvas is the renderer of v1, carried as code. What follows was read in that code on
2026-11-26; it is how every status of V2 is drawn. Nobody redesigns a cell.

- **A concept** is a matte sphere, 24 px in radius at 100%, in the colour of its domain product,
  with a thin rim of the same colour. Nothing is drawn around it or inside it.
- **A domain product** is a region tinted with its colour, with its name in capitals above it.
  The colour is the same for every cell of the region, in every view and in every interface.
- **Waiting for approval**: the element is drawn lighter, with "awaiting approval" under its name.
  Approval shows a green rim for a moment; rejection is a red fade. Nothing else marks either.
- **In a conflict**: the cell pulses toward red until a Governor decides.
- **A relationship** is a curve from one concept to the other, brighter toward its target, with an
  arrow head and its action on a chip. "Is a" is dashed, with a hollow head. "Equivalent to" is
  dotted. A conflict is a jittering red line. A relationship that waits for approval is lighter.
- **Birth**: a concept taught from another is born from it by division — the neck, the throb, the
  furrow and the recoil of v1 — and the child visibly comes out of its parent. A concept with no
  parent appears in the region of its domain product directly, by the renderer's own entrance
  (decision D-104). Proposals appear while a person speaks or while knowledge is read.
- **Pointing and selecting**: pointing at a concept lights its neighbourhood and dims the rest;
  after 300 ms the panel of the concept opens in a card beside it, for reading (section 8.1), and a
  "+" shows at the top right of the cell (FR-MOD-28). A click keeps the neighbourhood lit and fills
  the inspector. There is no selection ring. Focus on a domain product does the same for its region.
- **Data coverage** (an overlay): a concept with data shows its records, its source and its
  freshness under its name; a concept without data is dimmed and reads "no data behind it".
- **A process shown on the model** (FR-PRO-09): nothing moves and every concept stays; a concept
  in no shown process is dim. A concept the process follows carries its life beside it: its states
  as small milestones in order, the last one filled, with the name and the status of the process; a
  proposed life is dashed. A concept that does steps says them under its name ("Role: Create,
  Approve"). A trigger is a tag with a bolt on the relationship it follows ("when Sent"). A short
  key at the top right names what is present: State, Last state, Trigger, Proposed. Steps, actions,
  rules and agents are not drawn on the model: they are in the process view (section 8.2).
- **What an agent reads** (an overlay) uses the focus of v1: the concepts of the contract stay lit
  and the rest dims.
- **Motion**: the canvas has one motion, the one of Arrange: a cell reaches its place in 1.3
  seconds. It is used by Arrange and by the switch between the model and the process view. With the
  Animations switch of the organization off, or the device setting "reduce motion", cells are
  placed directly (decision D-172). The reference is `design/motion/`.
- **Data sources are not drawn on the canvas** in version 1: the canvas holds concepts and
  relationships, as v1 decided on 2026-10-11. A data source is an item with its own page; the data
  behind a concept is the line under its name and the Data section of the inspector. The renderer
  keeps the squares and the binding lines of the reference, unused.
- **Several ontologies**: when more than one is shown, each has a hull filled lightly with the
  text colour, never a ring, with its name in capitals above it. With one ontology no hull is
  drawn: its name is the title of the canvas.
- **Arrange** lays the model out as a layered tree read from left to right, so that names and
  actions stay readable and relationships do not cross (the owner's requirement, v1 decision 163).
- **No key lies on the model.** What a status means is written under the cell itself; the Legend
  popover of the toolbar explains the lines. The two exceptions are the short key of a process
  shown on the model and the key of the process view, which name the shapes present.

### 2.2 The do-not rules

Each of these was rejected by the owner while v1 was built. They stay in V2.

- No glow, halo, particle, light bridge, shadow ghost, dotted rim or orbit line.
- No gamification: no level, point, trophy, bonus or unlock.
- No explosion and no flash when a cell divides. No stripe across a newborn cell, and no line
  inside a cell while its colour changes.
- No browser prompt, alert or confirm: dialogs only, each with a × to close it.
- No verb chips to choose the action of a relationship: a text box, with the icons to propose a
  change, to suggest and to reverse the direction.
- A switch has a fixed width and its column is aligned. A setting is enabled or disabled, never
  "shown" or "hidden".
- One colour per domain product, identical for all its cells. No brighter nuance inside a region.
- A hull is filled, never a ring.
- Groups are Ontaix's own: nothing depends on Microsoft for what a person may do.
- No dark mode and no theme switch.
- Nothing on a page that does not work: it is fixed or it is removed (v1 decision 177).

## 3. Layout system

```text
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ Header 48 px: Ontaix · search · help · person                                         │
├───────┬───────────┬──────────────────────────────────────────────┬───────────────────┤
│ Rail  │ Panel     │ Work area                                    │ Inspector         │
│ 76 px │ 216 px    │  page header 64 px (title, status, actions)  │ 376 px            │
│       │ (can be   │  content                                     │ (320–520 px,      │
│       │ folded)   │                                              │ can be folded)    │
└───────┴───────────┴──────────────────────────────────────────────┴───────────────────┘
```

One shell for everyone (FR-WSP-25, decision D-156). There is no switch between interfaces.

- **Header**: the product name, Ontaix — its tagline appears only on the sign-in pages; a search
  field that opens the command menu (Ctrl or Cmd + K); Help (wave 7, US-148), a menu: Help for
  this page, which opens its article in a new tab; Contact support; About Ontaix; the person's
  menu, shown by their initials: their name and roles, Profile (password, two-step
  verification, notifications), Switch organization for an account in several, and Sign out.
  Where the person is — workspace and item, or app — is shown by the breadcrumb of the page
  header, not by a selector in the header. No role, environment or version is written in the
  header.
- **Rail**: the areas the person may open, each an icon with its name under it, in this order:
  Home, Inbox (with its count), Workspaces, Catalog, Apps, Monitor, Governance; Admin portal stands
  at the bottom. An area the person may not open is absent. The rail never folds.
- **Panel**: the second level of the area the person is in — the workspaces, the pages of the
  Catalog, of Monitor, of Governance or of the Admin portal — and, inside an item or an app, its
  sections, with a way back above them. At most nine entries, with icon and label; more are grouped
  under a heading. It changes only when the person enters or leaves an area, an item or an app,
  never with what is selected on the page. Home and Inbox have no panel.
- **Work area**: one page at a time. A page has a header (title, status badge, at most one primary
  action and two secondary actions; more go in a menu) and its content.
- **Inspector**: details of what is selected in the work area. It is docked, resizable, and can be
  folded. It never covers the work area at 1280 px and above. It has at most three tabs.
- **What may float**: the proposal bar at the bottom centre of the canvas; menus and popovers
  opened by a click and closed by Escape or a click outside; the card of a concept; the two
  small boxes of the canvas, each anchored to its concept — new concept and relationship — closed
  with × or Escape, as in v1; toasts at the bottom right. Nothing else.
- **Never**: two inspectors, a dialog over a dialog, a panel over the canvas, a strip across the
  top of the canvas, a movable window.
- **Breakpoints**: 1280 px and above — rail, panel, work area and inspector. 900 to 1279 px — the
  panel folded, the inspector opens as a sheet over the right third and closes with Escape. Below
  900 px — one region at a time; the rail becomes a bar at the bottom and the panel a menu; the
  inspector is a full-screen sheet.

## 4. Navigation

The product is arranged as Power BI is: an organization holds workspaces, a workspace holds items,
and business users open what was published to them. The rail holds eight areas:

| Area | Second level, in the panel | Who sees it |
|---|---|---|
| Home | — | Everyone |
| Inbox | — | Everyone |
| Workspaces | The workspaces, also inside a workspace, whose folders and items are in its table and its breadcrumb; in an item, its sections | Builders, Owners, Administrators |
| Catalog | Items · Domain products · Concepts · Relationships · Rules · Metrics · Bindings; under Maps: Lineage · Connection map | Builders and above |
| Apps | The apps published to the person; in an app, its sections | Everyone |
| Monitor | Agents · Actions · Approvals · Quality · Cost | Builders and above |
| Governance | Overview · Releases · Recommendations · Value · Audit log · Evidence packs | Owners, Governors, Auditors |
| Admin portal | Users · Groups · Roles and scopes · Row-level security · Restricted properties · Organization · Policies · Single sign-on · Provisioning · Data processing · Channels | Administrators |

**Home** (H-01) is the first page after sign-in: the first rows of the Inbox, what the person
opened last, their apps and, for a builder, their workspaces; in a new organization, the first
steps (section 8.11). **Inbox** (G-02) is one list of what waits for the person. The names of the
areas and of Home are in use until the owner says otherwise (assumption A-054). The operator's
portal is apart and has a wider rail of its own.

### 4.1 Workspaces

The area Workspaces opens on the workspaces the person can enter, with the number of items of
each type.

A **workspace page** lists its content in one table: Name, Type, Status, Owner, Connected to, Used
by, Modified. One **New** action offers the types of item in four groups — Data: Data source,
Dataset, Dataflow (version 1.1); Meaning: Knowledge, Ontology; Work: Process, Agent, Action; Use:
App — and, below a divider, Folder and Import definition.

**Folders** arrange a workspace. The page shows the folders first, then the items at that level.
Opening a folder shows its content in the same table, and the breadcrumb shows the path. One
switch, By folder · Everything, lists all the items of the workspace with their folder as a
column; filters and search always look in the whole workspace. A folder is only a place: nothing
about connections, access or releases depends on it, and business users never see one.

**One pattern for every type**: New → choose the type → the creation page of that type → the
item's own editor. Creation is short; the editor is where the item is built (section 8.20). A
creation page is a full page, never a floating window.

| Item | Creation | Sections of its editor |
|---|---|---|
| Data source | Three steps: Connection · Scope · Limits. The Scope step creates its first dataset. | Overview · Tables · Checks · Drift · Limits · Connections · Settings; Query history where the data source keeps one (Should, W6) |
| Dataset | One short page: name, data source, tables and columns. | Tables · History · Connections · Settings |
| Dataflow (version 1.1) | One short page: name, first input. | Flow · Runs · History · Connections · Settings |
| Knowledge | One short page: name, topic, description, and the first files if they are at hand. | Material · Statements · Summary · Versions · Connections · Settings |
| Ontology | One page: name and what it describes; the first domain product and its owners; the questions it must answer (optional, one per line); how to start (empty, from knowledge, from a dataset, from an ontology file). | Model · Data · Conformance · Business logic · Test and release · Connections · Settings |
| Process | One short page: name, ontology, the concept whose states it follows; how to start (empty, a sentence, knowledge, data). | Map · Connections · Settings |
| Agent | One short page: built in Ontaix or built elsewhere; a purpose and a template, or the address of an agent card. | Contract · Activity · Approvals · Tests · Cost · Connections · Settings; Connection details for an agent built elsewhere |
| Action | One short page: name, ontology, concept, the transition it performs. | Definition · Activity · Tests · Connections · Settings |
| App | Four steps: Name and purpose · Connections · Audience · Content. | Content · Audience · Connections · Preview · Usage · Settings |

Rules of creation:

- Creation asks only what the item needs to exist. A type with few choices gets one short screen;
  a type with several approvals gets steps. The last step creates the item: there is no review
  step, because the checks that count come after it — the connection test, the owner's approval,
  the preview (D-087).
- Nothing is created before the person confirms. A step page keeps what was entered if the person
  leaves and comes back.
- The creation page says where the item will be created — the workspace, or the folder "New" was
  opened in — and lets the person change it.
- Everything chosen at creation can be changed later in the editor, except the type of the item.
- Opening an item opens its editor. The navigation then shows the sections of that item, and the
  breadcrumb (Workspace › Item) leads back.
- **Connections** and **Settings** are the last two sections of every editor and are the same for
  every type. Connections lists what the item is connected to and what is connected to it.
  Settings holds name, description, who can work on the item, archive, delete.

### 4.2 Apps

The area Apps opens on the apps published to the person; what waits for them across all their
apps is on Home and in the Inbox. Business users never see a workspace. A person with one app
lands directly in it. An app lives in Ontaix only: there is no Teams or Copilot surface, anywhere
in the product (decision D-079).

Opening an app shows its sections:

| Section | What it is |
|---|---|
| Ask | Questions and answers with their evidence, within the app's ontologies. |
| Metrics | The certified metrics of the app. |
| Agents | My own agents, which I create myself, and the agents attached to the app with what they did. |
| Approvals | Actions waiting for my approval. |
| Model | The Live model of the app's ontologies, read-only: what our words mean. |

A section that has nothing to show is absent, so that no page is empty by design: Agents when the
app allows no personal agent and has no agent attached; Approvals when no agent is attached
(decision D-106).

### 4.3 Catalog, Monitor, Governance and Admin portal

Four areas cover the whole organization. Each is a short list of pages in the panel:

| Area | Pages | What it answers |
|---|---|---|
| Catalog | Items · Domain products · Concepts · Relationships · Rules · Metrics · Bindings; Maps: Lineage · Connection map | What exists, who owns it, where it comes from, what uses it |
| Monitor | Agents (Registry · Personal agents · Unregistered callers) · Actions · Approvals · Quality · Cost | What runs, what it did, what it costs |
| Governance | Overview · Releases · Recommendations · Value (Ledger · Coverage and health · Demand) · Audit log · Evidence packs | What was decided, what it brought, the proof |
| Admin portal | Users · Groups · Roles and scopes · Row-level security · Restricted properties · Organization · Policies · Single sign-on · Provisioning · Data processing · Channels | Who may do what, and the settings of the organization |

Every list can be filtered by workspace, and shows only what the scope of the person allows.
Organization › Features holds the switches of the organization: Live capture, Voice input,
Uploads, Animations, Personal agents (FR-ADM-01).

### 4.4 Finding things

- **Command menu** (Ctrl or Cmd + K, or the search field of the header): go to any page, find any
  item or model element, run any action the person may run. Every action shows its shortcut.
  With nothing typed, it shows the items and pages the person opened last.
- **Breadcrumb** in the page header: workspace › folders › item › section, for example
  Operations › Procurement › Procure to pay › Audience. When the path is long, the middle folders
  fold into "…". In an app: Apps › app › section.
- **Search** shows where each result is: workspace and folder.
- **Deep links**: every page, item, section and selection has a URL. The Back button always works.
- **"Show on model"**: any object that touches concepts offers this action; it opens the
  ontology's Model section (or the app's Model section for business users) focused on those
  concepts with the right overlay.
- **Connections** are always visible: an item's Connections or Ontologies section shows what it uses and what
  uses it, and each entry is a link.

## 5. Surfaces: which one, when

| Need | Surface | Limits |
|---|---|---|
| Look at something selected; light edits (rename a draft, change one field) | **Inspector** | No wizard, no table wider than the panel, no more than three tabs. |
| Create or edit something with several parts: ontology, data source, rule, metric, process, agent contract, app, release | **Page** (with steps when the order matters) | One primary action. A step page shows all steps at the left and lets the person move back freely. |
| Confirm, or enter three fields or fewer | **Dialog** | One at a time. Always a × to close it, and Escape; Cancel sits beside its action. Never scrolls. Never a browser prompt, alert or confirm. |
| Learn about a concept without selecting it | **Hover card** | Read-only, appears after 300 ms, never covers the concept. |
| Report a result | **Toast** | One sentence and at most one action (Undo, Open). Errors that need action are not toasts; they stay on the page. |
| Choose from a short list | **Menu or popover** | Opened by a click, closed by Escape. |

Separation rule: a job gets its own page when it has its own object, its own states or more than
one section. Everything else stays in the inspector.

## 6. Common patterns

- **Object header**: name; status badge; owner; version; primary action; menu. The same on every
  object page.
- **Status badges**: Draft · Proposed · Approved · In test · Live · Published · Deprecated · At
  risk · Blocked · Rejected · Retired · Paused · Synced · Uncommitted · Excluded · Passed · Failed
  · Running · Waiting · Expired; for a statement Ready · Question · Conflict; for the verdict of the
  data Confirmed · Contradicted · No data; for a gap Open · Resolved · Merged. One wording, one
  colour each, defined once. Deprecated always
  shows its date and, where there is one, its replacement, on hover and in Details.
- **Restricted property**: where a person may read it, a restricted property carries a lock and its
  type — Personal data or Confidential. Where a person may not, it does not appear at all: no lock,
  no empty column, no count that reveals it.
- **Marks**: Certified (a person approved the definition), Generated (built for this question from
  approved elements), Reasoned from the model / Supported by the data / Confirmed by replay
  (recommendations). Each mark has a one-line explanation on hover and focus that says what it means
  and what to do: "Certified — you can rely on it"; "Generated — read how it was worked out
  before you rely on it".
- **Confidence**: three bands — High, Medium, Low — each with what to do: approve after a look;
  read the evidence; check with the speaker or the data. Never a percentage. For a statement of a
  knowledge item the band is computed by the platform from four checks, each shown as Passed or
  Failed (FR-KNW-20).
- **How this was worked out**: one order everywhere, in the inspector — what was counted
  (definitions, filters, period, your scope) · how, in plain words · where the data comes from and
  its time · what to keep in mind (records excluded, late data) · the query, folded. The words
  come from the platform, never from a language model (FR-ASK-12).
- **Made by AI**: a drafted element carries "Drafted by AI" until a person approves it. Ask and
  agent messages say once, in place, that an AI system produced them. No warning is repeated on
  every line.
- **Inbox**: the count in the header is only what waits for this person — proposals and requested
  actions to approve, flags to answer, connection requests. Everything else goes to the activity
  list of its page and, if the person chose it, to one daily summary by email.
- **Evidence block**: wherever a person decides, the evidence sits directly above the approval
  buttons: the sentence with its speaker and minute, the counts, the query (folded), the tests.
- **Proposal card**: type and origin; what changes: the element's name and its drafted content
  in full (a definition, an action, a type and a column, a table and a key), under "Drafted by
  AI" when a model drafted it, so that the click that approves sees what it approves (D-111);
  evidence; Approve (gold) and Reject, the other actions in the card's ⋯ menu; "needs a
  Governor" when it applies. The same card in every area.
- **Author and owner at once** (D-088): when the author is an Owner of what the change touches and the
  four-eyes policy does not ask for another person, the main action of the page is the approval
  itself — Approve, or Certify for a metric — and not Propose. One line under the button says why,
  and the audit log records the proposal and the approval. In every other case the action is
  Propose, and the request goes to the Inbox of the owners. This holds for a change the person
  composed and sees whole on the page. What a model, the engine or a file produced arrives in
  Changes, lighter on the canvas, and is approved there, even when the owner started it (D-111).
- **Property list**: the facts about one object are label and value pairs, in one order
  everywhere: Type, Status, Owner, then what is specific, then Modified and Modified by. The
  inspector of every editor opens with it.
- **Proposal bar**: one bar at the bottom centre of every editor. Its hint names the item
  ("Describe a change to this model"); it takes text or voice; its button is Propose. What it
  produces is a draft the person reviews (section 8.20).
- **Tests**: a table — Test case, Expected, Result — with the results Passed and Failed. A test
  sends nothing and changes nothing; this is said once, in Help, not on the page.
- **Lists**: one table component — filter chips, search, sort, column chooser, 50 rows per page,
  CSV export, selection with bulk actions that appear only when rows are selected.
- **Forms**: labels above fields; help text below; errors beside the field and summarised at the
  top; the primary button names its effect ("Send to Test", not "Submit").
- **Long jobs** (discovery, transcription, checks, replays): a progress line with the current step
  and counts; the person can leave; a notification arrives at the end; the job's page shows its
  history.
- **Destructive actions**: impact shown first; confirmation names the object; Undo offered where
  the action can be reversed.
- **One menu for the rest**: an object shows at most one primary action and two secondary ones.
  Every other action is in one ⋯ menu, in a fixed order, the destructive ones last and in red.
  There is never a row of small buttons (the owner's requirement in v1, decisions 160 and 162).
- **Switches**: a fixed width, aligned in one column. A setting reads Enabled or Disabled.

### 6.1 States every screen must have

| State | Content |
|---|---|
| Empty, first use | What this page is for, in one sentence. The one action that starts it. No illustration that could pass for data, no sample content. |
| Empty, filtered | "Nothing matches these filters" and a Clear filters action. |
| Loading | Skeleton of the real layout within 100 ms; a spinner on a button that waits more than 250 ms (v1 rule). |
| Partial | What loaded, and a line for what did not, with Retry. |
| Error | What failed in plain words, what was not changed, the next step, and a reference the person can give to support. |
| No permission | What the page is, and who can grant access. Never a blank page or a raw 403. |
| No data behind it | The element exists in the model but has no binding. Says so and offers "Bind data" to those who may. |
| Unavailable | The data source, engine or language model is down: what still works, when it was last reached. |

## 7. Page inventory

Each page lists its purpose (P), primary action (A) and inspector (I). Pages marked with a wave are
built in that wave and are absent from the product before it (no placeholders).

### 7.1 Common

| ID | Page | Notes |
|---|---|---|
| C-01 | Sign in | Local account or single sign-on; Forgot password (W1); links to the privacy notice and the terms of use (W7). Local accounts carried from v1, W0; single sign-on W1 |
| C-02 | Two-step verification | Enrolment at the first sign-in that requires it, code entry, recovery code. W1 |
| C-03 | Choose organization | For an account that belongs to several. Carried from v1. W0 |
| C-04 | No access · Not found · Error | Each says what happened and offers a way back. No access says what the page is and who can grant access, and offers Request access with a reason (W3). W0 |
| C-05 | Profile | From the user menu: password (carried, W0); two-step verification (W1); notification preferences (W3). The profile has no setting for motion (D-172). W0 |
| C-06 | Invitation | Opened from the link of the invitation email: choose a password, or continue with the work account. Says how long the invitation is valid; links to the privacy notice and the terms of use (W7). W1 |

### 7.2 Workspaces

| ID | Page | P · A · I |
|---|---|---|
| B-01 | Workspaces | P: the workspaces I can enter; an empty page says what a workspace is. A: New workspace (Administrator). The ⋯ menu of a workspace holds Rename, Members and Archive. W1 |
| B-02 | Workspace, and a folder opened | P: the folders and items at this level. A: New; Members; Recycle bin (Administrators of the workspace, W1). I: item summary and its connections. W0 with ontologies; folders W1; the other types as their waves arrive |
| B-03 | New folder | Dialog: name. A: Create. W1 |
| B-04 | Move to | Popover: the folders of the workspace as a tree. A: Move here. W1 |
| B-05 | New workspace | Dialog: name, description. A: Create. The creator becomes its Administrator and Builder. W1 |
| B-06 | Workspace › Members | P: the two groups of the workspace, administrators and builders, with their people. A: Add people (Administrator of the workspace). W1 |
| B-07 | Workspace › Recycle bin | P: the deleted items of the workspace — type, name, folder, deleted by, deleted on, purged on. A: Restore; Delete for good. Administrators of the workspace only. W1 |
| B-08 | Ontology › Import | Step page: File · Mapping (each element as new, or as equivalent to an existing concept; the totals of what will be proposed sit above the action). A: Propose. Opened from the Model menu and from New ontology. For ontology files: W0 (carried), mapping and repeated import W1. Documents also enter here until knowledge items exist (W2). |
| B-09 | New ontology | One page: Name and what it describes · First domain product and its owners · Questions it must answer (optional) · Start from (empty, knowledge, dataset, ontology file). A: Create. W0 (name, empty or ontology file); first domain product and owners W1; from knowledge and questions W3 |
| B-10 | Ontology › Model | P: see and grow the model. A: propose (bar); the "+" on a concept; Import and Export in the page header. Show lists States, the processes and the agents; with a process shown, the switch Model \| Process (section 8.1). I: Details — the panel of the concept, every section open — · Changes. The ⋯ menu of Details holds Deprecate (W3). W0 |
| B-11 | Ontology › Data | P: the datasets this ontology is connected to, its bindings, its state lists and its coverage. A: Connect dataset. I: binding detail — for a concept, its key, the property that labels its records and the column that gives its state. W1 (states W2) |
| B-12 | Discovery run | P: progress and proposed bindings. A: Review proposals. W1 |
| B-27 | Ontology › Conformance | P: the gaps between what people said and what the data shows — contradicted statements, conflicts, questions — each with its type, figure, status and owner. A: Resolve; Answer; Conformance report (W6). I: the gap, its records, its resolution. W2 |
| B-14 | Ontology › Business logic | Tabs Metrics · Rules · Proposals (the measures of a BI model, FR-DAT-19). A: New metric / New rule. I: definition, query, tests, last run. W2 |
| B-15 | Rule | Page: sentence · structure · query · tests · results — the trend, the breakdown by a property, what it did not evaluate · what-if (W6). A: Propose, or Approve when the author is an owner; Deprecate in the ⋯ menu. W2 |
| B-16 | Metric | Page: sentence · formula · query · tests; target and alert thresholds (Should, W6). A: Propose, or Certify when the author is an owner; Deprecate in the ⋯ menu. W2 |
| B-17 | Ontology › Test and release | Per domain product: changes since Live · checks · target questions and their coverage. Each target question is an answer test: Run, then Save as expected. A: Send to Test. W1 (questions W3) |
| B-18 | Release | Object page: changes · checks · impact · approvals · notes. A: Go Live (Owner); Back to draft while in Test; Roll back once Live; Compare. Listed in Governance › Releases. The ⋯ menu holds Export as OWL (FR-WSP-24). W1 |
| B-19 | Ontology › Connections | P: what this ontology is connected to, what is connected to it, requests waiting. A: Connect. W1 |
| B-20 | New knowledge | One short page: name, topic, description, first files (optional). A: Create; the editor opens on Material. W2 |
| B-21 | Knowledge › Material | P: files and sessions with their status. Opening a file shows it as received, sentence by sentence, each with its result — Used, No fact, Off topic — the count of each and a filter (section 8.8). A: Upload; Add statement, from a sentence. I: file detail and speakers; for a sentence, the statements it is used in. W2 |
| B-22 | Knowledge › Statements | Two panes, linked both ways: the material as received on the left, the statements by type on the right, conflicts first, each with its status — Ready, Question, Conflict — and the verdict of the data. A: Propose, in the bar — ask for a change, read it before and after, Apply. I: the statement — Prepared for, Parts, Confidence with its checks, Evidence, Question — and Answer, Correct wording, Discard (section 8.8). W2 |
| B-23 | Knowledge › Connections | P: the ontologies connected to it and what each made of it — proposals by type and status, statements that produced nothing. A: New ontology; Connect dataset. W2 |
| B-24 | Knowledge › Versions | P: the versions of the statements — Version, Date, Author, Reason, In use. A: Use this version; Compare. I: what changed in the selected version. W2 |
| B-25 | Knowledge › Summary | P: what the statements of the version in use prepare for each type of item — Ontology, Process, Business logic — with the number of statements behind each. A: New ontology; New process; or Open. W2 |
| B-30 | New data source | Step page: Connection (with the connection test) · Scope (the tables and columns to read, which become its first dataset) · Limits. A: Connect data source. W1 |
| B-31 | Data source | Sections: Overview — the system as a map of its schemas and tables, with size, freshness and restricted columns · Tables · Checks · Drift · Limits · Connections · Settings; Query history where the data source keeps one (Should, W6). A: New dataset; Test connection and Pause in the page header. W1 |
| B-32 | New dataset | One short page: name, data source, tables and columns. A: Create; the editor opens. W1 |
| B-33 | Dataset | Sections: Tables · History · Connections · Settings. Tables: each table as a card with its columns and, for each column, the property bound to it and whether it is restricted. A: Add table. I: the selected table or column. A dataset is Live, or Loaded by a dataflow (W9). W1 |
| B-34 | New dataflow | One short page: name, first input. A: Create; the editor opens. W9 |
| B-35 | Dataflow | Sections: Flow · Runs · History · Connections · Settings. Flow: three linked zones — the flow, the steps of the selected box, sample rows with a profile above each column — and a JSON view of the same definition. A: Refresh now. I: the selected step. W9 |
| B-40 | New agent | One short page: built in Ontaix or built elsewhere; a purpose and a template — for an agent built elsewhere, the address of its agent card (optional, with Read card), its name, purpose, platform and owner. A: Create; the editor opens on the drafted contract. W4 |
| B-41 | Agent | Sections: Contract · Activity · Approvals · Tests · Cost (the spend against the budget) · Connections · Settings; for an agent built elsewhere, Connection details in two parts: what the agent needs to call Ontaix (addresses, identity, grant, credentials shown once, rotate, revoke) and what Ontaix needs to send it a task (its agent card, its A2A address, its authentication). Contract: five linked cards — Trigger · Data access · Actions · Agents · Approval and limits — and the test cases. A: Submit for approval; Run tests; Replay; Pause and Resume in the page header. I: the selected card, or the trace of a run. W4 (actions, approvals and tasks between agents W5) |
| B-50 | New app | Step page: Name and purpose · Connections · Audience · Content. A: Create app. W3 |
| B-51 | App | Sections: Content · Audience · Connections · Preview · Usage. A: Publish. Content also says whether users may create personal agents. W3 (agents W4, usage W6) |
| B-60 | Item › Settings | The last section of every editor, the same for every type: name, description, who can work on it, archive, delete (impact shown first; the item goes to the recycle bin of its workspace). For an ontology also Empty the model, as a proposal (the Reset model of v1). W1 |
| B-61 | Workspace › Git integration | P: the repository the workspace is linked to and the Git status of each item. Not connected: a form — Git provider, Repository, Branch, Folder, Access token. Connected: the connection as a property list; the items in a table — Name, Type, Git status, Version, Last synced. A: Connect and sync; Test connection; Disconnect workspace. I: Sync history. Administrators of the workspace only. W6 (changes from the repository W9) |
| B-62 | Import definition | Dialog: the file, what it holds, where it goes. A: Import; the items arrive as drafts. Export definition is in the ⋯ menu of an item and of a domain product. W1 |
| B-70 | New process | One short page: name, ontology, the concept whose states it follows; Start from (empty, sentence, knowledge, data; with data, the period and the share of records a transition needs). A: Create; the editor opens on the map. W4 |
| B-71 | Process | Sections: Map · Connections · Settings. Map: the process view of section 8.2 — one line per concept, its states and its steps; toolbar Process · Designed or Observed · Period · Metric · zoom · Model \| Process; the figures Records in period · Conformance · Median duration. A: Submit for approval; the "+" on a step; New agent, from a state. I: the process with its steps in order and its deviations, or the selected step or state. W4 (actions W5) |
| B-80 | New action | One short page: name, ontology, concept, the transition it performs. A: Create; the editor opens. W5 |
| B-81 | Action | Sections: Definition · Activity · Tests · Connections · Settings. Definition: four linked cards — Applies to · Changes · Conditions · Permissions — then Preview (Property, Current value, New value) and the test cases. A: Submit for approval; Run tests; Pause and Resume in the page header. I: details and the target system, with Test connection. W5 |

### 7.3 Apps

| ID | Page | P · A · I |
|---|---|---|
| U-01 | Apps | P: the apps published to me. A: Open an app. W3 |
| U-02 | App › Ask | Conversation in the centre (max 860 px). A: Ask. I: How this was worked out, in the fixed order of section 6. A row that names a record opens its page (U-11). W3 |
| U-03 | App › Metrics | List. I: definition and lineage. W3 |
| U-04 | Metric | Value, trend, breakdown. A: Export. W3 |
| U-05 | App › Agents | Two groups: My agents, then the agents of the team. A: New agent, for a personal agent. I: what it does, last runs or last messages. W4 (personal agents W6) |
| U-06 | App › Approvals | List: waiting, decided. I: the action and its evidence. A: Approve / Reject. W5 |
| U-07 | Approval | One approval on one page: the landing page of the email link and the phone layout. W5 |
| U-08 | App › Model | Read-only: a list of words with their meaning and a search; the canvas as a second view. A: Suggest a change. I: the meaning of the word. W3 |
| U-09 | New personal agent | One page: a sentence or a template · the recipe as a short form · what it would have sent · what it may and may not do. A: Create my agent. W6 |
| U-10 | My agent | What it watches, what it sent, each message with its figure and definition. A: Pause, Change, Delete. W6 |
| U-11 | Record | One supplier, one order, one plant: its properties; its related records by relationship, the first ten of each with the total; the certified metrics split by it; the Live rules it matched at their last run. Opened from a row of an answer, a rule result or a breakdown. Nothing on it is stored. The actions its state allows are offered in the page header (W5). W3 |

### 7.4 Home, Inbox, Catalog, Monitor, Governance and Admin portal

| ID | Page | Notes |
|---|---|---|
| H-01 | Home | P: the first rows of my Inbox, what I opened last, my apps and, when I build, my workspaces; in a new organization, the first steps (section 8.11). A: open. W1 |
| G-01 | Governance › Overview | Four figures with their lists behind; open risks — an element without an owner, a deprecated element still in use, an agent past its review date. W0 with the figures of v1; the figures of FR-GOV-01 from W1, growing each wave |
| G-02 | Inbox | An area of the rail, with its count: one list of what waits for me, by type — connection and access requests, questions of a knowledge item and gaps of an ontology included. W1, grows each wave |
| G-03 | Governance › Value | Tabs: Ledger (gained, protected, saved; incidents stopped are protected entries) · Coverage and health (with the time to Live) · Demand, each line with the action that would certify it. A: Value report (choose a period; PDF, JSON). W6 |
| G-04 | Catalog › Items · Connection map | Items: every item of every workspace, with type, workspace, folder, owner and status. Connection map: every connection, each type of item in its column, from knowledge and data sources to ontologies, processes, actions, agents, apps and people; an agent that may send a task to another agent is linked to it. W1, grows each wave |
| G-05 | Catalog › Domain products | Owner, version, coverage, release status; several ontologies in one view. A domain product whose owner group has no active member shows No owner (W1). Domain products carried, W0; the rest W1 |
| G-06 | Governance › Releases | List; opens B-18. W1 |
| G-07 | Catalog › Lineage | Pick a starting point — a statement, a column, a property, a concept, a state, a transition, a rule, a metric, a process, an agent or an action; the path from end to end, left to right; period selector. W1 |
| G-08 | Catalog › Concepts · Relationships · Rules · Metrics | Lists, with the home of each concept. (Carried, as lists of the Catalog) W0 |
| G-09 | Catalog › Bindings · Monitor › Quality | Bindings: the list, W1. Quality shows rule results (W2) and drift (W1). Knowledge, data sources and datasets are types of Catalog › Items. |
| G-10 | Monitor › Agents | Tabs Registry · Personal agents · Unregistered callers. Every agent, every platform, with its owner and its review date, and a grouping by platform (agents, calls, cost); personal agents apart, by app and by person; unregistered callers. A: Pause on a row, on a platform and for all agents, each with Resume. W4 (personal agents W6) |
| G-11 | Catalog › Items, apps | Every app, its owner, its ontologies, audience, status and usage. W3 |
| G-12 | Monitor › Approvals | All approvals, with status and age. W5 |
| G-13 | Governance › Recommendations | Open, accepted, dismissed, measured. I: the statement, its strength, its figures, what accepting would draft; Accept and Dismiss. W6 |
| G-14 | Monitor › Actions | Every action, with its owner, its concept, its target system, its status and its runs. A: Pause on a row. W5 |
| G-15 | Monitor › Cost | Language-model cost and the usage against the caps of the organization (carried, W0); agent cost against budgets (W4). |
| G-16 | Admin portal › Users · Groups · Roles and scopes · Row-level security · Restricted properties | Users: invite, disable, remove, reset two-step verification, erase (W7); a user or a group synchronized by SCIM is marked and changed only in the identity provider (W7). Groups and their members. Roles on a scope. Row-level security: the values of a property a group may see for a concept. Restricted properties: each property marked as personal data or confidential, and the groups that may read it. W1 |
| G-17 | Governance › Audit log | Filter, search, export (carried, W0); verify the chain (W1). |
| G-18 | Governance › Evidence packs | Create and download. W6 |
| G-19 | Admin portal › Organization · Policies · Single sign-on · Provisioning · Data processing · Channels | Organization, with Features: the switches Live capture, Voice input, Uploads, Animations and Personal agents · Policies · Single sign-on · Provisioning (W7) · Data processing · Channels (W5). Policies hold the session limits, the retention of the recycle bin and the review period of agents. The settings of v1 that stay, W0; policies, single sign-on and data processing W1 |

### 7.5 Operator's portal

| ID | Page | Notes |
|---|---|---|
| O-01 | Operator's portal | For the platform operator only, apart from the shell of an organization: Organizations (create, rename, disable, enter with a support session, users, the support address shown in Help — W7) · Platform audit log. Carried from v1, W0; its column and its choice "Companies" leave with the company object (D-080), and the list shows the workspaces of each organization. Inviting the first Administrator of an organization by email arrives with invitations, W1. Deleting an organization — what will be removed is shown, and its name is typed in full — W7. |

## 8. The pages that need care

### 8.1 Ontology › Model (B-10)

- Work area: the canvas, edge to edge. A canvas toolbar (44 px, top of the work area, not
  floating): ontologies shown; the **Show** menu — None, Data coverage, States, the processes
  connected to the ontology, each with a check, and the agents; several processes can be checked,
  and no other choice combines with another; **Domains** filter (replaces the v1 domains card);
  Arrange; zoom; Legend (a popover); and, while a process is shown, the switch Model or Process as
  the last control (FR-PRO-10). With processes shown the toolbar says how many.
- The proposal bar floats at the bottom centre: one 42 px pill, as in v1.
- The canvas has no root cell. The name of the ontology is the title of the canvas, domain products
  are its regions and concepts are its cells. A concept is taught directly: there is no company
  to create or to link first (decision D-080).
- The page header holds Import and Export. What a dropped or chosen file is — an ontology file or
  a document — is detected, not asked: an ontology file opens Import (B-08); a document goes to
  the knowledge item connected to this ontology, and the person is told where it went.
- Inspector tab **Details**, with nothing selected: the ontology and its domain products, each
  with its colour, its owners, its version and its status. Add a domain product is here; the ⋯ menu
  of a domain product holds Rename, Change colour, Change owners and Delete. Each is a proposal
  (FR-MOD-12).
- Inspector tab **Details**, with a concept selected: the panel of the concept, every section
  open, in this order: definition, domain product, version, other names · Properties (type, column,
  share filled) · Data (dataset, table, records, checks) · Relationships · States (the source
  property, then Step, State, Value, Records) · Rules · Metrics · Used by (process, agent, action;
  "Show on model" on a process) · History · Evidence. A person can fold a section, and the panel
  remembers it. The panel scrolls; the name and the status stay at its top, with one ⋯ menu that
  holds every action on the concept, in the order of v1: Grow concept · Lineage ·
  Expand… · Rename… · Move to domain product… · Delete. There is no row of buttons at the bottom.
- The sections that hold elements — Properties, Relationships, States, Rules, Metrics — have a "+"
  in their header; the form opens in place (a property: Name, Type, Column), and a click on a row
  opens the same form on it. Every form ends with Propose. A rename or a delete first shows its
  impact: Item, Type, Use, and who approves (FR-MOD-11).
- **The card of a concept**: pointing at a concept for 300 ms opens the same panel in a card
  beside it — same sections, same order, same rows — for reading: no ⋯ menu, no "+", no action.
  It scrolls, the pointer can move onto it, and it stays while the pointer is on the concept or on
  the card. It never covers its concept, opens on the side with more room, and does not open for
  the concept the inspector already shows. One component, two places (decision D-188).
- **The "+" of the canvas**: pointing at a concept shows one "+" at its top right. It opens one
  menu: a search field, then Model (Concept, Relationship, Property, State), Business logic (Rule,
  Metric), Automation (Agent). The row under the pointer is previewed on the canvas as a proposal
  (dashed); choosing it opens its small form (decision D-194).
- **A process on the model**: Show › a process, or "Show on model" on the row of a process under
  Used by, draws it as section 2.1 says. The inspector then shows the processes shown, with their
  status, their concepts, their roles and their triggers, and Hide. Pressing Process on the switch
  opens the process view (section 8.2) with the same process, the same selection and the same
  inspector; Hide, or Show › None, returns to the plain model.
- Dropping one concept on another opens the relationship box at that concept; "Grow concept" opens
  the new-concept box. Both are the small boxes of v1.
- The History section of a concept, and of a domain product, lists its versions; any two can be
  compared side by side (FR-MOD-10).
- With several concepts selected (Shift or Ctrl and a click), the toolbar shows their number with
  Delete selected and Clear selection.
- The canvas is drawn as section 2.1 says: the statuses, the overlays and several ontologies.
- Inspector tab **Changes**: the proposal queue with its count; Approve all and Reject all sit in
  the tab header.
- The v1 drawer, changes panel, legend card, domains card and shortcut hints no longer float: their
  content lives in the inspector, the toolbar, and the command menu.

### 8.2 Process (B-70, B-71)

The process view is the canvas of the model, rearranged to be read like a sentence, from left to
right (FR-PRO-11, decisions D-189 to D-192, D-195). It is drawn with the parts of the ontology.

- **Lines**: each concept the process follows stands at the start of its own line, as its cell,
  and its life runs to the right. Only the concepts of the selected processes are drawn, each once.
  The region of the domain product, its title and the relationships of the model are not drawn.
- **A concept that does steps** (a role) stands above the line, over the steps it does, with one
  link to each. It is the same sphere, never a person or another sign.
- **One shape for each kind**, and only a concept is a sphere:

| Kind | Shape |
|---|---|
| Concept | Sphere, in the colour of its domain product |
| State | Milestone on the line; the last state is filled |
| Step | Pill on its arrow, with its verb |
| Action | Filled tile |
| Rule | Shield |
| Agent | Four-point star |
| Trigger | Tag with a bolt, on a grey curve from the state that starts the step |
| Deviation | Dashed red bracket, with its name and its records |

- **Under a step**, by name, nearest first: the action that performs it, the rules that must
  hold, the agent that asks for it and when ("after 3 days"). **Under a state**: its name and, in
  Observed, its figure. Under those, in Observed, the deviations. A step takes the width of what
  stands under it.
- **A trigger** leaves a state and lands on the step it starts. A concept that a trigger starts
  has a dotted line from its cell to its first step, placed after the state that starts it, so
  the layout follows cause and effect.
- **Figures** (decision D-192): one kind at a time, always with its unit. By default the records
  in each state ("130 records"). The Metric control changes it to the records of each step in the
  period or to its median duration. Three figures sit above the view: Records in period,
  Conformance, Median duration. No order number is drawn: the line gives the order.
- **Designed and Observed**: Designed shows no figure. What is Draft or proposed is dashed, and a
  state or a step that the ontology does not hold yet stays dashed until the Owner of its domain
  product approves it.
- **No data**: the line of a concept without data is dimmed and reads "No data"; its states and
  steps carry no figure and are left out of every measure.
- **The key** at the top right names the shapes present in the view.
- **Toolbar**, in this order: Process — the list of the processes connected to the same ontology,
  each with its status and a check, then All processes and New process; above seven entries it
  starts with a field to find one — · Designed or Observed · Period · Metric · zoom · the switch
  Model or Process, last. There is no Arrange and no Legend: the view is laid out by rule and its
  key lies on it.
- **Several processes**: each keeps its lines; a Draft is dashed; a concept that does steps in
  two processes is drawn once, between their lines; a trigger between two processes goes from a
  state on one line to a step on another. The view zooms to fit.
- **The switch Model or Process** (FR-PRO-10, decision D-158): one canvas. Towards Process, what
  is not the selected process leaves, each concept of the process goes to its place with the same
  shape and size, each line grows in the order of the process, and the header, the panel and the
  toolbar change at once. Towards Model, the reverse. The process, the selection and the inspector
  stay. Each view has its own address.
- **Inspector**, with nothing selected: the process — status, owner, description, knowledge it was
  created from, its steps in order, numbered ("1 Create → Created"), each with its concept and
  what does it or starts it, and its deviations with their share and View records. With a step
  selected: "Step 3 of 9", its verb, its transition, role, action, rules, trigger, agents, with
  Open action. With a state selected: its records, its transitions, its agents, and New agent.
- **By hand** (decision D-193): pointing at a step or at a concept shows a "+". On a step: Process
  (Step before, Step after, Another path), Business logic (Rule), Automation (Action, Agent).
  "Step after" asks for one word, the verb, and the state is named after it. A selected step is
  changed in a form: Name, Role, Action, Rules, Trigger. The bar takes a sentence. Every way ends
  with Propose.
- **Creating from data** (FR-PRO-02): the view opens on the states and the transitions the records
  followed, as a Draft; a step has no verb until a person names it.
- The list view shows the same content as two tables, States and Steps.
- Not in version 1: following one record along the view.

### 8.3 Agent: the contract (B-40, B-41)

- New agent is one short page. One choice first: built in Ontaix, or built elsewhere. Then one
  field, Purpose, and the templates. For an agent built elsewhere instead: Agent card address, an
  optional field with the action Read card, then Name, Purpose, Platform and Owner; the card fills
  Name and Purpose, and the inspector shows what else it says — Version, Protocol, Authentication,
  A2A address, Skills (FR-AGT-19). Its identity is made when the agent is created. Create agent
  opens the editor on the drafted contract.
- The contract is five cards joined by arrows, read left to right: Trigger, Data access, Actions,
  Agents, Approval and limits. Each card is a short property list. A card with nothing allowed says
  so: "Allowed actions: None", "Allowed agents: None".
- **Trigger**: Type and what that type needs — for a state trigger: Concept, State, Condition (on
  entry, or after a time in the state). Add trigger adds another. The inspector of the card lists
  the six trigger types: State, Rule, Schedule, Question, API call, Agent task. For an agent built
  elsewhere the card reads "Type: Managed on its platform", with the platform.
- **Data access**: the ontologies the agent connects to and, in each, the concepts and
  properties it reads, with the row filter that applies. Their Owners approve with the contract.
- **Actions**: each action by name, with its mode as a badge: Automatic, Requires approval, Not
  allowed. The default is Requires approval.
- **Agents** (FR-AGT-18): each agent this one may send a task to, by name, with its mode as a
  badge: Automatic, Requires approval, Not allowed. The inspector of the card shows, for the
  selected agent: Mode, the tasks of the month and the last task; Effective access — what both
  contracts allow, by concept, with Actions; Not included — what the receiver may read and the
  sender may not, with the reason; and the three modes with what each does.
- **Approval and limits**: Assigned to, Escalation, Run limit, Budget and, when the agent sends
  tasks, Task limit.
- The test cases are a table under the cards. Run tests replays the agent on the last 30 days.
- The page header carries the status, the class the platform derives from the contract —
  Read-only, Supervised or Autonomous — and the actions Submit for approval and Run tests. An
  Autonomous contract names the Governor who must approve as well (FR-AGT-02, FR-AGT-03).
- The contract page, and the card of the agent in an app, open with three lines written from the
  contract: what it does automatically · what requires approval · what is not allowed.
- **An agent built elsewhere** has the same contract. Run tests runs the contract suite through
  the gateway. Its Connection details say what Ontaix governs: what passes through the gateway.
- **An agent that accepts tasks** has the trigger Agent task. The inspector of the trigger shows
  its A2A address under the gateway, the address of its agent card and the agents that may send
  it a task, which are those whose contract names it.

### 8.4 Release (B-18)

- Four sections in order: What changes · Checks · Impact · Approvals. The page header shows the
  state and the one action the viewer may take now.
- A failed check opens to its evidence. There is no "override" control anywhere.
- While a candidate is in Test, Back to draft withdraws it: the draft is changed and sent to Test
  again. The withdrawn candidate stays in the history of the domain product.
- Compare opens two releases side by side. Once Live, Roll back replaces Go Live.

### 8.5 App › Ask (U-02)

- The answer leads with the result, then one line: mark, release, freshness.
- "How this was worked out" opens the inspector in the fixed order of section 6. Definition and
  query are there, not in the conversation, so that answers stay short.
- A rule result or a metric shows the records it could not evaluate or excluded, in one line under
  the result ("310 not evaluated: no promised date"), never hidden.
- One line under the question box says that answers are produced by an AI system from the
  company's approved definitions.
- A refusal is an answer of its own type: reason, then the next step as a button. Where data is
  missing the button is "Ask the owners to connect it", which sends a suggestion to the Owners;
  a second button opens the meaning of the word in the Model section.
- Under an answer, Ask offers at most two next questions. They come from the release, not from a
  language model: the same result split by a dimension the metric allows, and a certified metric
  or rule on the same concept.
- "This is wrong" is one click plus a reason; the person sees "sent to the owner of …".

### 8.6 Approval (U-07)

- One screen, readable on a phone without scrolling for the usual case: what the agent wants to
  do, why (rule and figures), what happens if approved, then Approve and Reject.
- Reject asks for a reason. Both buttons state the effect ("Approve: send 3 reminders").
- Under the effect, one line says how many records or people it touches and whether it can be
  undone ("3 emails to 3 suppliers. Cannot be recalled once sent.").

### 8.7 Workspace (B-02)

- One table, not cards: type, name, status (Draft, Live, Published, At risk), owner, connected to,
  used by, last change. Folders come first, with the number of items inside. Filter chips by type.
- The switch By folder · Everything sits beside the chips. In Everything, a column shows the folder.
- New opens a menu of the types of item, grouped by family, then Folder; each type has its own creation page, and what is
  created lands in the folder that is open.
- A row menu holds Open, Rename, Move to, Settings and Delete. Move to lists the folders of this
  workspace only. Deleting a folder that is not empty is refused, with the reason. Delete moves an
  item to the recycle bin; an item on which another is connected cannot be deleted, with the reason.
- An empty folder says so and offers New.
- The inspector shows the selected item's summary and its connections in both directions, with Open.
- An empty workspace says what a workspace is for and offers the natural first items that exist
  in the wave, each by its name and icon only: Data source, Knowledge and Ontology (Ontology
  alone in wave 0; Data source and Ontology in wave 1).
- Members, in the page header, opens the two groups of the workspace and their people (B-06).
  Recycle bin, beside it for an Administrator of the workspace, opens the deleted items (B-07).

### 8.8 Knowledge (B-20 to B-25)

A knowledge item is read along the path of its material, in the order of its panel: Material (the
original), Statements (the breakdown), Summary (what is prepared), then Versions, Connections and
Settings (decision D-164).

- **New knowledge**: Name, Topic, Description, first files. Topic is required and has one helper
  line: "Sentences off this topic are not used." (FR-KNW-23).
- **Material**: files and sessions with their status; upload by button or by drop; progress per
  file; a failed file says why.
- **A file, opened**: the file exactly as received, in a table — Time, Speaker, Sentence, Result
  for a transcript; Page, Paragraph, Sentence, Result for a document. Result is one of: Used, with
  the types of its statements; No fact; Off topic. Four figures sit above the table — Sentences,
  Used in statements, No fact, Off topic — and they add up. Chips filter on each result. A run of
  sentences with the same result that no statement uses is one folded row with its count, which
  opens. Selecting a sentence shows, in the inspector, its result and the statements it is used
  in; Add statement starts a statement from it. Filtered on Off topic, the page is the check of
  the filter: every sentence left out can be read.
- **Statements**: two panes. Left: the material exactly as received — a transcript with its
  speakers and times, a document with its pages. Right: the statements, grouped by type,
  conflicts first; each row shows the statement, its status — Ready, Question, Conflict — where
  it comes from, how many times it was said, its confidence and, in a column Data, the verdict of
  the data: Confirmed, Contradicted with its records, No data (FR-KNW-24). Figures above:
  Statements, Ready, With a question, In conflict, Version in use. Selecting a statement
  highlights its sentence on the left; selecting a sentence highlights the statements it is used
  in.
- **The inspector of a statement**, always in this order: the type and the statement · Prepared
  for (for example "Business logic, rule") · Parts — a table Part, Value, Origin, where Origin is
  Said, Inferred or Not said · Confidence, with its level as a badge and its four checks, each
  Passed or Failed: Quote in the material, Names and numbers in the quote, Second reading,
  Required parts (and Heard clearly for a recording) · Evidence, the quotes with speaker and time ·
  Question, when a part is not said: the question as text and one field named after the part
  ("Counted from"), with the values to choose. Actions: Answer, Correct wording, Discard. For a
  recording, each quote has Listen (FR-KNW-22).
- **Summary**: figures of the version in use — Sentences, Used in statements, No fact, Off topic,
  Statements, then the statements by item. One card for each type of item: Process, with its steps
  in order (Step, Concept, From, To, Role, Trigger) and New process; Ontology, with tabs Concepts,
  Relationships, Properties and New ontology; Business logic, with its rules and metrics. A card
  opens the item when it exists.
- **The bar** takes a change in the person's words: reword, merge, split, delete, add. The answer
  is a panel over the right pane: the statements concerned, before and after, the label "Drafted
  by AI", and the buttons Apply and Cancel. Nothing changes before Apply.
- **Versions**: a table — Version, Date, Author, Reason — with the badge In use on one row.
  Selecting a row shows what changed. Use this version puts an earlier version in use; Compare
  shows two versions side by side. When an earlier version is in use, the header of the item
  says that a newer version exists.
- **Connections**: one row per ontology connected to it: proposals produced, approved, rejected,
  waiting. "Open changes" goes to that ontology.
- A statement is never shown as part of an ontology before it is approved there, and no agent or
  app reads a statement: they read what was approved and released (decision D-169).
- While no ontology is connected to the knowledge item, its pages offer "New ontology", which
  opens New ontology with this item chosen.

### 8.9 App (B-50, B-51)

- **Content** shows the app as its users will see it, section by section, with what the builder
  sets beside each: starting questions, metrics shown first, agents attached, and one switch for
  Ask — "Also answer questions that need a drafted query", off by default, with one line that
  says what it means.
- **Connections** lists the ontologies and domain products, each with its approval status. When
  the builder is an Owner of a connected domain product, creating the app approves that connection
  and its audience in the same action (D-088); the last step says so before the button.
- **Audience** lists the groups, each with its approval status: a group added after the connections were
  approved waits for the Owners; a group removed loses the app at once. An Administrator can
  create a group from this step; a Builder who is not one sees who can.
- **Preview**: choose a member of the audience and see the app with their rights.
- The page header shows Draft, Published, or Published with changes not yet published, and one
  action: Publish, or Publish changes.

### 8.10 Personal agents (U-05, U-09, U-10)

- A business user creates one alone, in three moves: say it or pick a template, read the short
  form, create. No approval, no builder.
- The page states the limits in plain words, beside the form: it reads only what you already see
  in this app; it tells only you; it never sends anything to someone else. Below it, one action:
  Ask a builder for more.
- "What it would have sent" replays the recipe on the last 30 days, so the person sees whether the
  threshold is right before creating.
- A message from a personal agent is one sentence with the figure, its mark and a link to the
  metric or the answer. It never arrives without its definition one click away.
- My agents come first in the Agents section, because they are the person's own. The agents of the
  team keep their own group and their blue mark.

### 8.11 First steps (H-01)

- In a new organization Home carries the first steps in its work area: Create a workspace · Add knowledge or connect a data source · Create an ontology · Release a
  domain product · Publish an app.
- Each step shows Done, Next or Later, one sentence that says why, and one action on the step that
  is Next. Nothing else on the page competes with that action.
- It is a block of the page: never a window, a tour or a chain of tooltips. "Hide" removes it and
  the user menu brings it back. It leaves by itself when the first app is published.
- It holds no sample content (section 12): a step that is not done shows nothing but its sentence.

### 8.12 The screens

- `design/screens/` holds one picture per screen for every window of the product, in the order of
  the rail. Its `README.md` lists each screen with its window, its page and, where it belongs to
  one, its step of `docs/10-the-first-day.md` or of `docs/12-the-first-month.md`.
- `design/motion/` holds the change between the model and the process view as a page that plays
  it: the reference for the motion of section 2.1.
- The pictures are the reference for layout and wording. This document wins on behaviour and on
  the states a picture does not show (loading, error, no permission).
- Every picture follows the standard of section 10. A picture that breaks it is a defect.
- The screens name no organization: the shell shows the workspace, as section 3 says. Their data
  is the reference data of the test plan (section 3), which the automated run of the same steps
  reads. A person field shows the person who did the act — who uploaded, approved, certified or
  published — never the person who is looking at the screen (R10).
- The pictures show the product when version 1 is complete. During the waves a page shows only
  what exists then: the New menu of wave 3 has no Agent, and an app has no Agents section.
- The canvas of the model is drawn as section 2.1 says. The product draws it with the renderer
  of v1, which wins over a picture on every detail of a cell, a line or a region.
- A toast confirms an approval on the page where the person goes next ("Late delivery is
  approved"), so that the person never wonders whether it was taken.
- A breakdown of rates that sit close together (on-time rate by plant) is drawn as dots on one
  shared scale with the value beside each, not as bars from zero: bars would look the same.
- In an app, the model page is a list of words with their meaning (D-089). It names no ontology,
  workspace, folder or binding.
- New metric and New rule show, under the sentence, the statement heard in knowledge that says
  the same thing, with its speaker and minute. It is kept as evidence of the item (D-084).

### 8.13 Agent (B-41)

- The page header shows the status — Draft, Proposed, Live, Paused — and the one action the viewer
  may take now: Replay for a builder; Pause or Resume for the Owner and for a Governor. A paused
  agent is refused at its next call, within 5 seconds; the page says who paused it and when.
- **Activity** lists each run with its trigger, its result, its cost and its duration. A run opens
  its trace in the inspector (FR-AGT-08). A run started by a task reads "Agent task", with the
  agent it comes from; its trace adds Task from, Effective access, the text of the task and
  Returned to.
- **Cost** shows the spend of the month against the monthly budget of the contract, with the
  calls and, where they are known, the tokens. When the budget is reached the agent is paused and
  its owner is told (FR-AGT-10).
- **Connection details**, for an agent built elsewhere, in two columns. Left, what the agent needs
  to call Ontaix: Gateway (MCP address, REST address, OpenAPI description and, for each agent it
  may send a task to, the A2A address of that agent), Identity (Platform, Client identity),
  Authentication (Grant type, Token address, Token lifetime and, for the authorization code
  grant, Authorization address and Redirect address), Credentials, shown once when they are made,
  with Rotate and Revoke, both audited (FR-AGT-11). Right, what Ontaix needs to send it a task:
  Agent card (Address, Version, Skills, Read, with Read again) and Tasks to this agent (A2A
  address, Protocol, Authentication, Credentials, with Set credentials) (FR-AGT-19, FR-GTW-11).

### 8.14 Settings › Channels (G-19)

- One list: each channel with its type — in-app, email, webhook — its name, its status and the
  agents that use it. In-app is always there and needs no setup.
- Add a channel is a dialog. For email: a name and the address that receives the replies. For a
  webhook: a name and the address. Ontaix makes the signing secret, keeps it in the secret store
  and shows it once, so that the receiver can check each message.
- Test sends one message that says it is a test. Disable stops the channel at once. Delete shows
  the agents that use it first.
- Whom an agent may write to is said by its contract, never by the channel. No channel writes to
  a client system, and there is none into Microsoft Teams or Copilot (decision D-079).

### 8.15 Profile (C-05)

- One page from the user menu, in sections: Password · Two-step verification, with enrol, replace
  and recovery codes (wave 1) · Notifications: in the app, by email, one daily summary (wave 2).
  It has no setting for motion: Animations is a switch of the organization (decision D-172).
- A person in several organizations switches from the user menu (C-03).

### 8.16 Data source › Query history (B-31, Should)

- Shown only where the data source keeps a history of queries.
- It lists families of measures that compute the same thing in different ways, each with the gap
  between them on current data.
- From a family: New metric, already filled in, or the conflict between two definitions, which a
  Governor decides (FR-DAT-16, FR-MET-05).

### 8.17 Metric: target and alerts (B-16, Should)

- A target, a lower threshold and an upper threshold, each optional. They belong to the version
  of the metric: setting them is a proposal.
- The target is a line on the trend, in the ontology and in the app. When a refreshed value crosses a
  threshold, the owner group is told once (FR-MET-07).

### 8.18 The page of a record (U-11)

- Header: the record's name — the property that the binding of its concept names as its label, or
  else its key — then the concept and the data time. No status badge: a record is data, not a
  definition.
- Left, two thirds of the width: the properties, as a list of name and value in the order of the
  model; then one short table per relationship — the first ten related records, the total, and
  Show all, which opens Ask with the question written.
- Right, one third: the certified metrics split by this record, each with its value, its mark and
  its trend; then the Live rules it matched at their last run, each with its sentence, its severity
  and the time of that run.
- Every figure opens "How this was worked out". A related record opens its own page; Back returns. A
  concept without data behind it has no record page and says so (S6).

### 8.19 Recycle bin (B-07)

- A deleted item leaves the workspace at once and appears here with the date it will be purged.
  Restore puts it back in its folder — or at the top of the workspace if the folder is gone — with
  its connections as they were.
- Delete for good asks for the name of the item to be typed, says that it cannot be undone, and is
  audited.

### 8.20 The editor of an item

- One pattern for the nine types. **Centre**: the item drawn as what it is, built by acting on
  the picture. **Right**: one inspector with everything about what is selected, starting with its
  property list. **Bottom centre**: the proposal bar.

| Item | The picture in the centre |
|---|---|
| Data source | The system as a map: its schemas and tables, with size, freshness and restricted columns |
| Dataset | Its tables as cards with their columns; lines to the data source and to the ontologies that use them |
| Dataflow (version 1.1) | The flow from inputs to outputs, the steps of the selected box, sample rows |
| Knowledge | The material as received beside the statements it produced |
| Ontology | The model canvas of section 2.1 |
| Process | The map of states and transitions, designed and observed |
| Agent | The contract as five linked cards: Trigger, Data access, Actions, Agents, Approval and limits |
| Action | The definition as four linked cards: Applies to, Changes, Conditions, Permissions |
| App | The app itself, as a chosen member of its audience sees it |

- A picture shows the real thing: nothing is drawn that the server does not hold (P3, P4).
- The status of each element is drawn on the picture: approved; proposed, lighter; no data,
  hollow; error, with its reason in the inspector.
- A selected card, node or state takes the selection border. No halo, glow or ring.
- The bar is the same in every editor: its hint names the item — "Describe a change to this
  model", "Describe a change to this process" —, it takes text or voice, and its button is
  Propose. The platform drafts the change; the draft appears on the picture, lighter, and in the
  inspector with Accept and Discard, under the label "Drafted by AI".
- Every picture has a list view, one click away in the toolbar, with the same content and the
  same actions (section 11).
- Zoom, fit and full screen are one control of the toolbar, as on the model: the zoom as a
  percentage, which opens a menu with Zoom in, Zoom out, Actual size, Fit and Full screen.
  Nothing sits at the bottom right of a picture.

### 8.21 Dataset (B-32, B-33)

- **Tables**: one card per table, with its columns as rows: Column, Type, Property, and a lock
  where the property is restricted. A line joins two cards where a binding uses a join.
- The header says Live, with the name of the data source, or Loaded, with the name of the
  dataflow and the time of its last refresh (version 1.1).
- Add table opens the tables of the data source that the dataset does not hold yet. Removing a
  table or a column that a binding uses shows the impact before it is confirmed.
- **History**: a table — Version, Date, Modified by, Change — with Restore on each row.

### 8.22 Action (B-80, B-81)

- The definition is four cards joined by arrows: **Applies to** (Concept; Transition, from one
  state to another), **Changes** (the properties it sets and how each value is given),
  **Conditions** (the state required, the rules that must hold), **Permissions** (the groups
  that may request it; Agents: Allowed or Not allowed).
- **Preview**: a table for one chosen record — Property, Current value, New value. It runs
  nothing.
- **Tests**: Test case, Expected (Allowed or Blocked), Result.
- The inspector shows Details — Domain product, Status, Owner, Used by — and the Target system:
  System, Interface (REST API or webhook), Service account, Permission, with Test connection.
- **Activity** lists each request: Requested by, Record, Status, Approved by, Date. A failed run
  shows the answer of the target system.
- On an approval (U-06, U-07) the same Preview table sits above Approve and Reject.

### 8.23 Git integration (B-61)

- Opened from the workspace header, beside Members and Recycle bin.
- **Not connected**: a form — Git provider (GitHub, Azure DevOps, GitLab, other Git server),
  Repository, Branch, Folder, Access token — with Test connection and Connect and sync.
- **Connected**: the connection as a property list — Git provider, Repository, Branch, Folder,
  Authentication, Sync direction, Last synced — and the items of the workspace in a table: Name,
  Type, Git status, Version, Last synced. Git status is Synced, Uncommitted or Excluded; version
  1.1 adds Update required and Conflict.
- The inspector holds Sync history: for each sync its Date, Synced by, Commit and Items, and
  View on the Git provider. Scope lists what is included and what is excluded.
- A sync that failed shows Failed on its row of the history, with the reason and Retry.

### 8.24 Dataflow (B-34, B-35) — version 1.1

- **Flow**, at the top: few boxes — tables in, joins and unions, tables out — arranged left to
  right by the platform; "+" on a box adds the next one; no free wiring.
- **Steps**, at the right: the steps of the selected box in plain words, each editable, movable
  and removable.
- **Data**, at the bottom: sample rows with a profile above each column — filled, distinct,
  type — refreshed at each step. The menu of a column header offers the changes that fit it.
  Where the data policy does not allow sample rows, profiles only.
- A switch shows the JSON definition, validated as it is typed, in step with the flow.
- **Runs**: Date, Duration, Rows, Result.

### 8.25 States in the model (B-10, B-11)

- A concept that has states shows them in its inspector, under its properties: a bar of the
  share of records in each state, then one row per state with its count.
- Property list of the state list: Source property, Approved by, Approved on, Used by.
- A state list proposed by discovery arrives in Changes like any proposal, with the values found
  and the number of records in each.
- Transitions are edited from the inspector of a state, or on the map of a process.

### 8.26 A product that starts empty

- A new deployment holds no organization. The platform operator creates the first one in the
  operator's portal (O-01) and invites its first Administrator; nothing else is created.
- A new organization holds no workspace, no item, no group other than its administrators and no
  figure. Each page shows its first-use state (section 6.1).
- No screen, list, chart or message is filled by a sample.

### 8.27 Conformance (B-27)

The check of what people said against what the data shows (FR-MOD-27, decisions D-160 and D-163).
The name of the section is in use until the owner says otherwise (assumption A-054).

- The section stands after Data in the panel of an ontology, with the number of open gaps.
- Figures above the list: Statements, Confirmed by the data, Contradicted, No data.
- One table: Gap, Type, Said, The data shows, Status. Type is one of: Contradicted statement,
  Statements in conflict, Question from the data. Chips filter by type and on Open.
- The page header holds the number of open gaps as a badge and two actions: Run check, which
  computes the verdicts again, and Report (wave 6).
- Inspector of a contradicted statement: Status, Owner · Said, the quote with its speaker and its
  time · The data shows, the period and the figures · Resolution, three choices, each with what it
  does: "The statement is right" — the records are deviations and stay on the process; "The
  statement is wrong" — it is corrected by a proposal; "The data is wrong" — a check opens on the
  dataset. Actions: Resolve; a second action shows the records.
- Inspector of a question from the data: what the data shows, "No statement describes it", one
  field, Answer, with its helper line "Saved as a statement under the name of its author", and the
  actions Answer and Not relevant.
- Report opens a dialog: Title, From, To, what to include — contradicted statements, statements in
  conflict, questions from the data, statements without data, confirmed statements — and the
  format, PDF or JSON. A: Create report.
- Knowledge › Statements shows the same verdict for each statement, in its column Data.

### 8.28 Home (H-01)

- One page, no panel and no inspector. Its blocks, in this order: Inbox, with the first rows of
  what waits for the person and a link to the whole list · Recent, what the person opened last ·
  Apps, the apps published to them · Workspaces, for a person who builds.
- A block with nothing to show is absent. In a new organization the first steps take the place
  of the blocks (section 8.11).
- At 360 px the blocks stack in the same order.

### 8.29 Creating from data (B-09, B-70, B-14)

Data is the second way in, beside knowledge (decision D-161). What comes from data is a proposal.

- **New ontology**, Start from: Empty · Knowledge · Dataset · Ontology file. With Dataset, the
  person checks the datasets to read. The model opens with the proposed concepts, properties,
  relationships and state lists, drawn as proposals, each with the table and the figures it comes
  from. A proposal from data has the words of the system as its name and no definition.
- **New process**, Start from: Empty · Sentence · Knowledge · Data. With Data: Period, and
  "Propose a transition followed by" — at least 1%, 5% (the default) or 10% of the records. The
  process view opens on the proposed states and transitions, as a Draft.
- **Business logic › Proposals**: the measures of a BI model. One table: Measure, Read from,
  Definition, Against the model. Against the model is one of: Same as a metric, with Link;
  Conflict, with the figures of both and Open conflict; New, with New metric.

### 8.30 Lineage and the connection map (G-07, G-04)

- **Lineage** reads from left to right, in columns: Knowledge and data · Model · Business logic ·
  Process and action · Agent and app · People and systems. It starts from what the person picks —
  a statement, a column, a property, a concept, a state, a transition, a rule, a metric, a process,
  an agent or an action — and shows what it comes from on its left and what uses it on its right,
  down to the people who approve and the system an action writes to. Chips: Start, Period,
  Release. Under the map, the use in the period.
- **Connection map**: every connection of the organization, each type of item in its own column,
  so that every link reads from left to right: Knowledge and data sources · Datasets · Ontologies ·
  Processes and actions · Agents · Apps · People. An agent that may send a task to another agent is
  joined to it. Chips: Workspace, Connections with their number, Waiting.

## 9. Key flows

1. **Knowledge to ontology**: Workspace › New › Knowledge → upload a transcript or a recording →
   digest → open or create an ontology → connect it to the knowledge → proposals in Changes →
   approve.
2. **Ontology to data**: Workspace › New › Data source (3 steps) → Ontology › Data › Connect a
   data source → Run discovery → review bindings with checks → approve → coverage on the model.
3. **Sentence to rule**: Business logic › New rule → sentence → structure and query → test
   cases → Propose → owner approves (one action when the author is the owner).
4. **Draft to Live**: Test and release › Send to Test → checks → owner opens Release → Go Live.
5. **Ontology to app**: Workspace › New › App → connect to one ontology or several → audience →
   content → preview → Publish → the app appears in Apps.
6. **Question to answer**: Apps › app › Ask → answer with mark → inspector for definition and
   query → flag or export.
7. **Sentence to agent**: Workspace › New › Agent → contract → connection → replay → Propose → owner
   registers → starts at next Live.
8. **Agent to approval**: notification → Approval → approve → executed once → trace.
9. **Recommendation to measured result**: Ontology › Process › recommendation → inspector → Accept →
   proposals → release → result in Value.

10. **A personal agent**: Apps › app › Agents › New agent → a sentence → the short form → what
    it would have sent → Create my agent → a message → the metric with its definition.

11. **The first day**: first sign-in → first steps → workspace → knowledge → ontology → data
    source → a metric and a rule → release → app, with its audience group → Publish → a business
    user asks. The thirty steps, with the page of each, are in `docs/10-the-first-day.md`.

Every flow is a scripted end-to-end test and a scripted usability run.

## 10. Wording and format

The standard of every screen, written on 3 December 2026 from the content guidelines of shipped
products (section 15). A screen shows a label, a value, a status and an action; it does not
explain itself.

### 10.1 Words

- Vocabulary is the glossary of `docs/00-vision.md`. The words "workspace", "folder", "ontology",
  "knowledge", "connection", "binding", "MCP" and "schema" belong to the areas of builders and
  owners. In an app the product says "app", "model", "concept" and "data", and never shows a
  workspace or a folder.
- **R1.** A label is a noun or a short noun phrase. A button starts with a verb, or is an
  adjective and a noun ("New agent"), and what follows uses the same verb: Publish, Published.
  Sentence case everywhere. No sentence in a heading, a label, a button, a column header or a
  status; no end punctuation on them; no exclamation mark. An action has no article: Add rule,
  Connect dataset, Add statement, Restrict property. An approval button states its effect:
  "Approve: send order".
- **R2.** The screen does not explain itself: no sentence that tells what the screen does or does
  not do. A field may carry one short helper line when the value alone would mislead. The rest
  belongs to Help.
- **R3.** A status comes from the fixed list of section 6, in one or two words, shown as a badge.
- **R4.** One word per thing, and the market's word where one exists (section 10.4). No synonym.
- **R5.** A description exists only as content a person wrote or approved, in a field named
  Description.
- Messages addressed to the person — an error, a confirmation, an empty page — are short
  sentences, crisp and warm: the person is "you", the product is never "I" or "we".
- An error says what happened, what was not changed and what to do. It never blames the person
  and never shows a stack trace or an internal identifier other than the support reference.
- Machine-written text is labelled as such where a person might take it for a colleague's.
- Words that never appear in the product: demo, sample, test data, lorem, magic, AI-powered.
- Every string is in English and comes from one message catalogue, so that a thing keeps one name
  everywhere (D-131).

### 10.2 Numbers, dates, people

- **R6.** The percent sign against the number: 96.6%.
- **R7.** The currency symbol before the amount; a rate with a slash: €40/month, 50 runs/day.
- **R8.** Numerals everywhere; thousands separated; a unit after a space: 1.2 days.
- **R9.** One date and time format, from the locale of the person, never typed in a string:
  25 Nov 2026, 15:24. A period is 1–25 Nov 2026. Relative time ("2 hours ago") only for a live
  status, with the full date on hover; always the full date in history, audit, approvals and
  releases. Times are in the person's time zone.
- **R10.** A person appears by name. A person field — Approved by, Certified by, Uploaded by,
  Published by, Requested by — names the person who did the act, read from the record of that
  act, whoever is signed in. "You" belongs to messages, never to data.
- **R11.** An empty value is a dash.

### 10.3 Layout of information

- **R12.** Facts about an object are label and value pairs, in one order everywhere: Type,
  Status, Owner, then what is specific, then Modified and Modified by.
- **R13.** A list of things is a table with noun headers: Name, Type, Status, Owner, Modified.
  Numbers are aligned right. Actions sit at the end of the row or in its menu.
- **R14.** One separator per line at most. Three facts are three columns or three fields.
- **R15.** Tests and results are tables: Test case, Expected, Result — Passed or Failed.
- **R16.** Settings are a form: sections, labelled fields, a primary and a secondary button.

### 10.4 The market's words

| Area | Use | Not |
|---|---|---|
| Model | Property · Relationship · Binding · Restricted property · Row-level security · Status | Attribute · Relation · Protected attribute · Row scope · State of an element |
| Items | Data source · Dataset · Dataflow · Connection · Type | Source · Plug · Kind |
| Process | Process view · State · Step (a transition with its verb) · Transition · Trigger · Role · Records · Records in period · Records in state · Median duration · Rework · Deviation · Conformance | Link · Lane · Step marker · went back · what the data shows |
| Agent | Trigger · Add trigger · Agent task · Task · Agent card · Effective access · Purpose · Activity · Test case · Automatic · Requires approval · Not allowed · Read-only · Supervised · Autonomous | Started by · May do · Alone · Ask first · Never · Hand-off · Delegation |
| Approval | Approval · Assigned to · Requested by · Approve · Reject · Approved · Rejected | Decision · Would ask · Refuse |
| Improvement | Recommendation · Accept · Dismiss | Hypothesis · Validate |
| Results | Not evaluated · Excluded · Pause · Resume · Submit for approval · Propose | Cannot tell · Left out · Stop switch · Teach |
| Knowledge | Material · Statement · Part · Origin (Said, Inferred, Not said) · Topic · Result (Used, No fact, Off topic) · Conflict · Question · Summary · Confidence | Contradiction (between two statements) · Not used · Became · Nothing |
| Check against the data | Conformance · Gap · Confirmed · Contradicted · No data · Resolve · Resolution | Decision · Kind |
| Account | Two-step verification | Second factor |
| Git | Git integration · Git provider · Repository · Branch · Folder · Synced · Uncommitted · Excluded · Last synced · Disconnect workspace | Last commit · What is committed |

A business state — the state of a purchase order — is a State. The position of an element or an
item in its life — Draft, Proposed, Live — is its Status. The stages of a release are Draft,
Test and Live.

## 11. Accessibility and keyboard

- WCAG 2.2 AA. Every action reachable by keyboard; visible focus (v1 focus ring rule); logical tab
  order; Escape closes the top surface; focus returns to its origin.
- The canvas has a list equivalent: every concept and relationship can be reached and read without the
  canvas (Catalog › Concepts and Relationships; the Model list of an app). The same holds for every
  picture of section 8.20: a process map, a contract, a definition, a dataset and a dataflow each
  have a list view with the same content and the same actions.
- Live regions announce proposals arriving, jobs finishing and errors.
- Charts have a table view. Colour is never the only signal.
- Motion respects "reduce motion": the canvas stops animating and places cells directly.

## 12. Nothing hints at a demo — checklist

- No seeded organization, person, workspace, item or figure in any environment (D-153). A new
  deployment holds no organization, and a new organization starts empty, with first-use states.
- No company is named in the product, in its help or on its screens.
- No button, tab, column or menu item without a working server side.
- No "coming soon", no disabled feature shown as a promise, no placeholder chart.
- No environment badge, debug text or developer shortcut in a client build.
- No demo animation. The v1 "demo brain" is not part of the product build.
- No starter vocabulary: a new ontology receives only what someone said, typed or imported.
- Real limits, real errors, real waiting states.
- Help is real: each page links to its help article, written from the product as built.

## 13. What changes from the Ontaix v1 Studio

| v1 | V2 |
|---|---|
| Admin portal as an overlay page | Four areas of the rail: Catalog, Monitor, Governance, Admin portal |
| Drawer floating at the left of the canvas | Inspector tab Details |
| Changes panel at the right | Inspector tab Changes |
| Domains card and legend card over the canvas | Domains filter and legend popover in the canvas toolbar |
| Shortcut hints over the canvas | Command menu and Help |
| Dialogs holding lists and wizards | Pages |
| Tools row over the canvas | Navigation (destinations) and canvas toolbar (canvas actions) |
| Demo brain button | Removed from the product build |
| Companies page; one model per company; the company cell at the centre of the canvas | Workspaces and ontologies; several ontologies per organization; no company object and no root cell |
| Import dialog for documents | Knowledge items |
| No experience made for business users: a Member saw the canvas | Apps: apps published to groups |
| Colours, fonts, radius, motion, focus, contrast contract | Unchanged |
| Proposal bar | Unchanged |

Every change is recorded as a decision; the v1 UI contract is superseded only where this document
says so.

### 13.1 Every function of the v1 Studio and its place in V2

Read in `docs/ui-contract.md` of v1 on 2026-11-26. No function of v1 is dropped without a line
here that says so.

| In v1 | In V2 |
|---|---|
| Proposal bar: text, voice, the history of captions, the processing states | Unchanged, at the bottom centre of the canvas of Ontology › Model. Its placeholder names the ontology. It applies to the ontology that is open: the company selector is gone. |
| Import button and key I; the type of a file is detected | Import in the page header of Model. An ontology file opens Import (B-08). A document goes to the knowledge item connected to the ontology from wave 2; until then it is read as in v1. |
| Export dialog: format and scope | Export in the page header of Model; the same dialog. |
| Drawer of a cell | Inspector › Details. |
| More actions of the drawer: Grow a concept from it, Lineage, Expand…, Rename…, Move to domain…, Delete | The ⋯ menu in the header of Details, in the same order, worded as section 10 asks: Grow concept, Lineage, Expand…, Rename…, Move to domain product…, Delete. |
| New-concept box and relationship box on the canvas | Unchanged: small boxes anchored to the concept, closed with × or Escape. |
| Changes panel: Approve, Reject, Approve branch, Edit a draft, Approve all, Reject all | Inspector › Changes; the same actions and the same confirmations. |
| Selection bar: Delete selected, Clear selection | In the canvas toolbar while several concepts are selected. |
| Tools row: Arrange, Import, Add a company | Arrange in the canvas toolbar; Import in the page header; Add a company becomes New › Ontology in the workspace. |
| Domains card: focus a domain | The Domains filter of the canvas toolbar. |
| Legend card | The Legend popover of the canvas toolbar. |
| Shortcut hints; the keys P, D, L, G, A, I, S, F | The command menu and Help. Each key keeps its letter: P folds the inspector, G opens Governance for those who may, F is full screen. |
| Admin portal, an overlay | The areas Catalog, Monitor, Governance and Admin portal. |
| Admin › Overview | Governance › Overview: the figures of v1 in wave 0, those of FR-GOV-01 from wave 1. |
| Admin › Tenant settings | Admin portal › Organization. Kept, under Features: Live capture, Voice input, Document import (Uploads), Notify domain owners, Animations — the one setting for motion (D-172). "Two approvers for changes" becomes the four-eyes policy. Not carried: Members can propose, Several companies in one view, Company creation, Companies may interact, Show the relationship legend (decision D-105). |
| Admin › Appearance | Removed (D-090). The colour of a domain product is set on the domain product. Skip animation is not carried: Animations is one switch of the organization (D-172). The accent is the product's own: an organization does not change it. |
| Admin › Entities and Relationships, with their actions and multi-select | Catalog › Concepts and Relationships, with the same actions. |
| Admin › Entities › Reset model | Ontology › Settings › Empty the model: for one ontology, as a proposal that shows its impact (FR-MOD-11). Until item Settings exist (wave 1) it stays on Catalog › Concepts. |
| Admin › Companies | A workspace, which lists its ontologies, and Catalog › Items. |
| Admin › Domain products: new, edit, delete | Inspector › Details with nothing selected, and Catalog › Domain products. |
| Admin › Audit log | Governance › Audit log. |
| Admin › Cost management | Monitor › Cost. |
| Sign-in, Choose a new password, Change password, Switch organization | C-01, C-03 and the profile (C-05). |
| Platform portal: organizations, their users, platform audit log, support session | The operator's portal (O-01). Its column and its choice "Companies" leave with the company object; accounts are made by invitation from wave 1. |
| The company cell at the centre; the starter vocabulary of a new company | Not carried (decisions D-080, D-104 and D-105). |
| Demo brain | Not in the product build (decision D-010). |
| Layout on a phone and on a touch screen | Kept, through the breakpoints of section 3. |

## 14. UX review protocol

The UX reviewer is an agent that did not design or build the screen. It can block a pull request.

1. **First-use walk**: sign in as a new user of the target role on an empty organization and on
   the reference data; complete the story's flow with no knowledge of the code. Record every point
   of hesitation as a finding.
2. **Checklist**: the owner's principles of section 0; the do-not rules of section 2.2; the ten
   rules; the surfaces table; all eight states; wording; keyboard; 360 px,
   1024 px and 1440 px.
3. **Task scripts** for NFR-UXA-05, timed.
4. Findings are defects. A screen ships with no open finding of severity high.

## 15. Sources of the research (consulted 2026-11-25, 2026-12-02 and 2026-12-03)

Read as documentation and vendor pages, not as hands-on use.

- Figma, "Our approach to designing UI3" — https://www.figma.com/blog/our-approach-to-designing-ui3/
- Nielsen Norman Group, "8 Design Guidelines for Complex Applications" — https://www.nngroup.com/articles/complex-application-design/
- Nielsen Norman Group, "Modal & Nonmodal Dialogs" — https://nngroup.com/articles/modal-nonmodal-dialog/
- Nielsen Norman Group, "Progressive Disclosure" — https://nngroup.com/articles/progressive-disclosure/
- Nielsen Norman Group, "Designing Empty States in Complex Applications" — https://nngroup.com/articles/empty-state-interface-design
- Carbon Design System, dialog and empty-state patterns — https://carbondesignsystem.com/patterns/dialog-pattern
- PatternFly, empty state guidelines — https://patternfly.org/components/empty-state/design-guidelines
- Databricks, Genie and trusted assets — https://docs.databricks.com/aws/en/genie · https://docs.databricks.com/aws/en/genie/trusted-assets
- Snowflake, verified queries and semantic views — https://docs.snowflake.com/en/user-guide/views-semantic/verified-query-repository
- Palantir Foundry, Ontology-aware applications — https://palantir.com/docs/foundry/ontology/applications/
- Celonis Studio and Process Copilot — https://www.celonis.com/blog/celonis-studio-enhancements-make-building-apps-dashboards-and-actions-easier-than-ever
- Microsoft Fabric IQ ontology (preview) — https://learn.microsoft.com/en-us/fabric/iq/ontology/overview
- Microsoft Agent 365 registry — https://learn.microsoft.com/en-us/microsoft-365/admin/manage/agent-registry
- ServiceNow AI Control Tower — https://www.servicenow.com/docs/r/intelligent-experiences/aict-exploring.html
- OpenAI Agent Builder, node reference — https://developers.openai.com/api/docs/guides/node-reference
- Salesforce Agentforce Builder — https://www.salesforce.com/agentforce/agent-builder/
- Zapier Agents — https://zapier.com/blog/zapier-agents-guide/
- Atlan, governance workflows and personas — https://docs.atlan.com/product/capabilities/governance/access-control/best-practices/design-access-and-personas
- GitHub, pull request reviews and required checks — https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/approving-a-pull-request-with-required-reviews
- Linear, "Behind the latest design refresh" — https://linear.app/now/behind-the-latest-design-refresh
- Power BI Desktop views — https://learn.microsoft.com/en-us/power-bi/transform-model/dax-query-view
- Apollo's own study of UX patterns for people who supervise agents
  (`Agentic-Solutions-UI-UX-best-practices.md` in the Apollo folder, read for its lessons): trust
  that is calibrated, explanations in layers, confidence in bands, badges only for what waits,
  consequences stated before an action.

Wording and format (section 10), read on 2026-12-03:

- GitHub Primer, content guidelines — https://primer.style/design/foundations/content
- Microsoft Fluent 2, content design — https://fluent2.microsoft.design/content-design
- Microsoft Writing Style Guide, percent — https://learn.microsoft.com/en-us/style-guide/a-z-word-list-term-collections/p/percent-percentage
- Microsoft Writing Style Guide, numbers — https://learn.microsoft.com/en-us/style-guide/checklists/numbers-checklist
- Microsoft Writing Style Guide, date and time terms — https://learn.microsoft.com/en-us/style-guide/a-z-word-list-term-collections/term-collections/date-time-terms
- Microsoft, user interface text — https://learn.microsoft.com/en-us/windows/win32/uxguide/text-ui
- IBM Carbon, action labels — https://carbondesignsystem.com/guidelines/content/action-labels
- SAP Fiori, UI text — https://www.sap.com/design-system/fiori-design-web/v1-148/foundations/writing-and-wording/ux-writing/ux-writing-guidelines/ui-text
- Atlassian, date and time — https://atlassian.design/foundations/content/date-time
- GitLab Pajamas, date and time — https://design.gitlab.com/content/date-and-time
- Microsoft Fabric, Git integration — https://learn.microsoft.com/en-us/fabric/cicd/git-integration/git-get-started
- Power Automate, process mining — https://learn.microsoft.com/en-us/power-automate/process-mining-visualize
- Microsoft Copilot Studio, triggers — https://learn.microsoft.com/en-us/microsoft-copilot-studio/authoring-triggers-about
- Power Automate, approvals — https://learn.microsoft.com/en-us/power-automate/modern-approvals
- Microsoft Fabric IQ, ontology — https://learn.microsoft.com/en-us/fabric/iq/ontology/overview

States, actions and integration, read on 2026-12-02 and 2026-12-03:

- Palantir, ontology core concepts — https://www.palantir.com/docs/foundry/ontology/core-concepts
- Palantir, Ontology SDK — https://www.palantir.com/docs/foundry/ontology-sdk/overview
- Palantir, Ontology MCP — https://palantir.com/docs/foundry/ontology-mcp/overview/
- Palantir, action webhooks — https://www.palantir.com/docs/foundry/action-types/webhooks
- Palantir, virtual tables — https://www.palantir.com/docs/foundry/data-integration/virtual-tables/

The dataflow editor (section 8.24), read on 2026-12-02:

- Power Query, diagram view — https://learn.microsoft.com/power-query/diagram-view
- Fabric Data Factory, dataflows — https://learn.microsoft.com/fabric/data-factory/guide-to-dataflows-for-mapping-data-flow-users
- Azure Data Factory, mapping data flows — https://learn.microsoft.com/azure/data-factory/concepts-data-flow-overview
- Tableau Prep — https://help.tableau.com/current/prep/en-us/prep_about.htm
- Palantir Pipeline Builder — https://www.palantir.com/docs/foundry/pipeline-builder/
- React Flow — https://reactflow.dev/
- Monaco Editor — https://microsoft.github.io/monaco-editor/
- Glide Data Grid — https://grid.glideapps.com
