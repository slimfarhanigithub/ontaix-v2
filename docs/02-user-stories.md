# Ontaix V2 — Epics and user stories

Each story names its wave (see `docs/06-delivery-plan.md`), its requirements
(`docs/01-product-requirements.md`), its acceptance criteria and its pages. Every acceptance
criterion becomes an automated test that carries the story identifier. A story is done only under
the definition of done of `docs/05-test-and-quality-plan.md`.

How to read a story:

- **The first line** says who wants what, and what it brings them. A story that brings nothing to
  anyone is not built.
- **Refs** names the requirements the story delivers. Every requirement of version 1 is named by at
  least one story; the cross-check of the kit (`tools/check-kit.py`) fails when one is not.
- **Pages** names the pages of `docs/03-ux-specification.md` section 7 that the story builds or
  changes. Every page is named by at least one story, and a page is never built before the first
  story that names it.
- **Removed**: US-063, the export in the Apache Ossie format, which moved to Later with
  FR-MET-09 (decision D-123); US-026, the model in three languages, as the product is in English
  only (decision D-131). A removed number is not reused; it may appear only in the record of
  approvals.
- **A criterion that names something of a later wave** applies to it from that wave on: the test
  is extended when that thing arrives. A list of "metrics, rules, agents and apps" in a story of
  wave 1 holds, in wave 1, what exists in wave 1.

Waves: **W0** foundations · **W1** structure, data and release · **W2** knowledge and meaning ·
**W3** ask, apps and use · **W4** process, agents and the gateway · **W5** actions and approvals ·
**W6** improvement, value and Git · **W7** hardening · **W8** pilot · **W9** version 1.1 (dataflow,
changes from the repository), built beside the pilot.

---

## E1 — Foundations and access

### US-001 One shell, eight areas — W0
As any user, I want one application with one navigation, so that I always know where I am.
- The rail shows only the areas my roles open — Home, Inbox, Workspaces, Catalog, Apps, Monitor, Governance, Admin portal — and an area I may not open is absent. An area joins the rail in the wave of its first working page; a person whose roles open no area yet, a Member in wave 0, sees "No area". There is no switch between interfaces.
- An area shows its second level in the panel beside the rail and remembers my last page.
- A deep link opens the right area and page after sign-in, or a clear "no access" page.
- The product carries one name, Ontaix: in the header, on the sign-in page and in exports. Emails carry it from wave 1, when the first email is sent (US-004).
- Every page, message and export is in English; emails from wave 1 (US-004), help articles from wave 7 (US-148).
- Navigation is on the left, the work in the centre and one inspector on the right. Nothing floats over the work except the proposal bar, a menu, the card of a concept, the two small boxes of the canvas and a short message.
- A new organization is empty: no sample company, no seeded figure, no demo animation.
- Every page works with the keyboard alone and shows where the focus is.
- From wave 0, the areas hold the pages the admin portal of v1 had and that stay, each with its v1 behaviour: Overview and Audit log in Governance; Concepts, Relationships and Domain products in the Catalog; Cost in Monitor; the settings in the Admin portal, where a settings page saves with Save changes instead of applying each switch at once. The Appearance page is gone (D-090).
- One theme, the warm-stone light theme of the design system: no dark mode and no theme switch. The token tests of v1 pass: no raw colour outside the tokens, and every text pair meets its contrast.
- The header holds the product name, a search field that opens the command menu (Ctrl or Cmd + K) and the menu of the person, shown by their initials, with their name and roles inside; Help joins it with its menu in wave 7 (US-148). No role, environment or version is written in the header.
- A label is a noun, an action starts with a verb and has no article, a status comes from the fixed list, and one thing has one word on every page (UX specification section 10).

Refs: section 2 of the requirements, FR-WSP-25, UX specification sections 1, 3, 4, 10 and 12, NFR-UXA-01 to NFR-UXA-04.

Pages: the shell of every page; C-04; from wave 0: G-01, G-05, G-08, G-15, G-17, G-19.

### US-002 Sign in with my company account — W1
As a member of a client organization, I want to sign in with single sign-on, so that I need no new password.
- An Administrator configures an OpenID Connect provider and tests it before enabling it.
- A first sign-in creates the user in the default group; authorisation stays in Ontaix.
- Local accounts keep working when the organization allows them.
- Forgot password sends a link by email that works once, for one hour; the page says the same thing whether or not the address has an account; the new password ends my other sessions, and the change is audited.
- A session ends after 60 minutes without activity and after 12 hours in all, by default; an Administrator changes both limits in Policies.

Refs: FR-ACC-01, FR-ACC-02, FR-ACC-11, NFR-UXA-01 to NFR-UXA-03.

Pages: C-01, G-19.

### US-003 Two-step verification — W1
As an Administrator, I want two-step verification on local accounts, so that a stolen password is not enough.
- A user enrols an authenticator app and stores recovery codes.
- The organization can enforce it; it is always required for Administrators and Governors on local accounts.
- I enrol from my profile, or at my next sign-in when the organization requires it. An Administrator or a Governor with a local account goes no further before enrolling.
- A person who lost the device signs in with a recovery code; without one, an Administrator resets the two-step verification, and the reset is audited.

Refs: FR-ACC-03, NFR-UXA-01 to NFR-UXA-03.

Pages: C-02, C-05.

### US-004 Groups, roles and scopes — W1
As an Administrator, I want to give roles to groups on a scope, so that people see and do only what they should.
- I create groups, add members and grant a role on the organization, a workspace, an ontology or a domain product.
- I invite a person by email; the link is valid for 7 days and lets them choose a password or sign in with the company account.
- A change takes effect at the person's next request and is audited.
- Each list of the Catalog, of Monitor and of Governance shows only what my scope allows.
- The operator invites the first Administrator of a new organization the same way, from the operator's portal.
- Mail leaves from the operator's domain, which publishes SPF, DKIM and DMARC, so that an invitation reaches the inbox.
- Every email the product sends — an invitation, a Forgot password link — carries the one name Ontaix and is in English.

Refs: FR-ACC-04, FR-ACC-06, FR-GOV-07, NFR-UXA-01 to NFR-UXA-03.

Pages: G-16, C-06, O-01.

### US-005 Row filter — W1
As an Administrator, I want to limit the rows a group sees for a concept, so that a buyer sees only their plants.
- I define a scope as allowed values of a property of a concept, per group.
- Every answer, metric, rule result and agent read applies it; a test proves a scoped user never receives an out-of-scope row or count.

Refs: FR-DAT-13, FR-ASK-08, S3, NFR-UXA-01 to NFR-UXA-03.

Pages: G-16.

### US-006 Organization policies — W1
As an Administrator, I want to set the organization's policies in one page, so that the product behaves as our rules require.
- I set four-eyes, data policy, language-model policy, budgets, retention and notification defaults.
- Each policy states its effect in one sentence and each change is audited.
- A page tells me where our data is processed.
- Our content goes only to language-model deployments that process data in the EU data zone, unless our own policy accepts another one.
- Each type of data has a retention period I can set, never below its floor; the purge runs on schedule and each run is audited.
- I can switch off live capture, voice input and uploads for the organization, as in v1.
- I set the retention of the recycle bin and the review period of agents.
- The Owner of the domain product approves; a Governor's second approval is also needed for a sensitive change: a conflict, renaming or deleting an approved element, a relationship across domain products, an increase of an agent's permissions, a change to a Live rule or metric. In Changes such a proposal shows that a Governor is also needed and who can give it; under four-eyes "sensitive" its proposer never gives that approval.

Refs: FR-ADM-01, FR-ADM-02, FR-MOD-03, FR-MOD-04, FR-DAT-14, NFR-PRV-02, NFR-PRV-04, NFR-UXA-01 to NFR-UXA-03.

Pages: G-19, B-10.

### US-007 Organizations, memberships and the operator's portal — W0
As the operator and as a user of several organizations, I want what v1 offered, unchanged, so that nothing that already works is lost when the product changes its structure.
- The v1 acceptance tests for sign-in, sessions, organizations, memberships in several organizations, the operator's portal (the super admin portal of v1) and platform audit pass in V2, except the reading of the canvas by a Member: a Member works in Home, Inbox and Apps (FR-WSP-25), so in wave 0 a Member signs in and sees "No area" (US-001).
- A person of one organization never reads or changes anything of another: every table carries its organization and is covered by row-level security, and the isolation test runs on every table and every endpoint, the new ones included as they arrive. The engine store of each organization arrives with discovery, in wave 1 (US-032).
- My profile keeps the password of v1 and has no setting for motion: Animations is one switch of the organization, in the Admin portal (D-172). The language choice of v1 goes: the product is in English only.
- In wave 0 a session keeps the limits of v1, which are stricter: it ends after 30 minutes without activity and after 12 hours in all (A-043). The limits of 60 minutes and 12 hours, as settings of the organization, are a criterion of US-002 (wave 1).

Refs: FR-ACC-01, FR-ACC-05, FR-ACC-07, FR-AUD-04, FR-ADM-04, NFR-SEC-01.

Pages: C-01, C-03, C-05, O-01.

### US-008 Restricted properties — W1
As an Administrator, I want to restrict the properties that hold personal or confidential data, so that they reach only the people who need them.
- I mark a property as personal data or as confidential and name the groups that may read it; each change is audited and shown to the Owner of its domain product.
- For anyone else the property does not exist: it is absent from the model of an app, from answers, records, exports, stored results, gateway results and the messages of personal agents.
- A metric or a rule that uses a restricted property is protected the same way.
- Discovery proposes the mark for columns that look like personal data — names, email addresses, phone numbers, bank details — found by their names and by patterns checked in the data plane, and I decide.
- The profile of a column that looks like personal data is withheld from language models until I decide; the values and the profile of a restricted property never reach one.
- The authorization matrix proves that no read path returns a restricted property to a group that may not read it.

Refs: FR-DAT-21, FR-DAT-14, S3, NFR-UXA-01 to NFR-UXA-03.

Pages: G-16, B-10, B-11.

### US-009 Users and groups from our identity provider — W7
As an Administrator, I want our identity provider to create, change and deactivate users and groups in Ontaix, so that access follows people when they join, move or leave.
- Ontaix offers a SCIM 2.0 endpoint for users and groups; its token is created by an Administrator and shown once.
- A user deactivated in the identity provider loses access at the next request, and the personal agents of that person stop.
- A synchronized group can receive roles and be the audience of an app, like any group; it is changed only in the identity provider.
- Groups created in Ontaix keep working beside the synchronized ones.
- Every change that arrives by SCIM is audited.

Refs: FR-ACC-08, FR-ACC-04, NFR-UXA-01 to NFR-UXA-03.

Pages: G-16, G-19.

### US-194 Home — W1
As any user, I want one first page with what waits for me and what I use, so that I start my day in one place.
- Home is the first page after sign-in. It shows the first rows of my Inbox, what I opened last, my apps and, when I build, my workspaces.
- Each block shows only what my roles and my scope allow, and a block with nothing to show is absent.
- In an organization with no published app, Home shows the first steps (FR-WSP-16).
- At a width of 360 px the blocks stack, in the same order.

Refs: FR-USE-10, FR-WSP-25, FR-WSP-16, NFR-UXA-01 to NFR-UXA-03.

Pages: H-01.

---

## E16 — Workspaces, items and connections

### US-150 Workspaces — W1
As an Administrator, I want to arrange our work in workspaces, so that each team has its place.
- I create, rename and archive workspaces and name their Administrators and Builders.
- Creating a workspace makes me its Administrator and Builder, through two groups the product creates; I add colleagues to them from the Members page of the workspace.
- The area Workspaces opens on the workspaces I can enter.
- In an organization that came from v1, the first workspace is the one the upgrade made in wave 0 (US-025); I can rename it and create others beside it.

Refs: FR-WSP-01, FR-WSP-03, FR-WSP-04, FR-WSP-09, FR-WSP-15, FR-MOD-13, NFR-UXA-01 to NFR-UXA-03.

Pages: B-01, B-05, B-06.

### US-151 Items in a workspace — W1
As a Builder, I want to see and create the items of my workspace, so that I find everything in one place.
- The workspace page lists data sources, datasets, knowledge, ontologies, processes, agents, actions and apps with type, status, owner and last change.
- "New" offers the types that exist in the product at that wave, grouped by family — Data, Meaning, Work, Use — and no other.
- Each type opens its own creation page; after creation I land in the item's own editor, where a Settings section lets me change what I chose.
- Search and the command menu find items in every workspace I can enter. With nothing typed, the command menu shows the items and pages I opened last.
- New ontology names the first domain product and its owners; I am its Owner until I name others.
- The canvas, the proposal bar and the proposals of a model exist only inside the editor of an ontology.
- I create a concept directly in an ontology, in one of its domain products: there is no company to create or to link first.
- With nothing selected, the inspector of an ontology lets me change the owners of a domain product; the change is a proposal.

Refs: FR-WSP-02, FR-WSP-04, FR-WSP-08, FR-WSP-11, FR-WSP-15, FR-MOD-16, FR-CAP-11, NFR-UXA-01 to NFR-UXA-03.

Pages: B-02, B-09, B-60, B-10.

### US-152 Connection with approval — W1
As an Owner, I want to approve what connects to my ontology, so that I know who uses it.
- A Builder requests a connection; I see who asks, for what and what they will read; I approve or refuse.
- A connection can cross workspaces; nothing is copied.
- Inside my workspace, connecting my ontology to our knowledge or our data source needs no further approval; from another workspace, an Administrator of ours approves.
- Every item shows what it is connected to and what is connected to it; removing a connection shows its impact first.
- A connection can be asked from either end: from the item that reads, or from the item that is read.
- The Catalog shows the map of all connections of the organization, each type of item in its column, down to the people each app reaches.

Refs: FR-WSP-05 to FR-WSP-07, NFR-UXA-01 to NFR-UXA-03.

Pages: B-19, G-02, G-04.

### US-153 One home for a concept — W1
As a Governor, I want each concept defined once in the organization, so that several ontologies do not become several truths.
- A proposal that would define a concept already defined elsewhere offers to reuse it by reference.
- Keeping a separate definition raises a conflict for a Governor. The platform joins the two concepts by a "conflicts with" relationship; nobody draws or removes one by hand, and it leaves only when the conflict is resolved.
- A reused concept follows the Live release of its home; my domain product goes Live only when the concepts it reuses are Live in their home.

Refs: FR-MOD-17, FR-MOD-18, FR-MOD-01, NFR-UXA-01 to NFR-UXA-03.

Pages: B-10, G-02, G-08.

### US-154 Several ontologies together — W1
As a Governor, I want to see our ontologies in one view with their links, so that I understand the whole.
- The view shows each ontology, the concepts they reuse from each other, and their equivalences and conflicts.

Refs: FR-MOD-19, NFR-UXA-01 to NFR-UXA-03.

Pages: B-10, G-05.

### US-155 Folders in a workspace — W1
As a Builder, I want folders in my workspace, so that a large workspace stays easy to read.
- I create a folder, and a folder inside a folder, up to five levels. I rename it. I can delete it only when it is empty.
- "New" inside a folder creates the item there; the creation page shows where and lets me change it.
- I move an item or a folder to another folder of the same workspace; its connections, access, releases, history and links do not change.
- The workspace page shows folders first, then items; one switch lists everything; search shows where each result is.
- A folder gives no access and needs no approval; business users never see one.

Refs: FR-WSP-12 to FR-WSP-14, NFR-UXA-01 to NFR-UXA-03.

Pages: B-02, B-03, B-04.

### US-156 First steps in a new organization — W3
As the first Administrator of a new organization, I want the product to show me the path to a first app, so that I am never lost on an empty page.
- Home shows the steps to a first app, each with its status and one action; the empty Workspaces page says what a workspace is.
- The steps are part of the page; I can hide them; they leave when the first app is published.
- Each empty page on the path — workspace, knowledge, ontology, data source, app — says what it is for and offers the one action that starts it.
- The first day runs by script from an empty organization to a first certified answer by a business user: steps 1 to 27, step 29 and the Inbox of step 30 in wave 3; step 28 and the rest of step 30 join the script in wave 6, with personal agents, the demand list and the usage of an app. The script starts from a product that holds no organization.
- A person who has never seen the product reaches the timed targets of a first use without help, measured by the scripted usability runs.

Refs: FR-WSP-16, NFR-UXA-05, `docs/10-the-first-day.md`, NFR-UXA-01 to NFR-UXA-03.

Pages: H-01, B-01, and the first-use state of B-02, B-20, B-09, B-30 and B-50.

### US-157 A recycle bin for items — W1
As a Builder, I want a deleted item to be recoverable for a while, so that one wrong click never loses a model, a data source or an app.
- A deleted item goes to the recycle bin of its workspace for the period our policy sets: 30 days by default, between 7 and 90.
- An Administrator of the workspace restores it — with its folder, its connections as they were, its releases and its history — or deletes it for good.
- An item on which another item is still connected cannot be deleted; the page names what is connected to it.
- While it is in the bin nothing reads it: its own connections are suspended, and a deleted app leaves Apps at once.
- At the end of the period it is purged, and the purge is audited.

Refs: FR-WSP-18, FR-ADM-01, NFR-UXA-01 to NFR-UXA-03.

Pages: B-07, B-02, B-60.

### US-158 One editor for every item — W1
As a Builder, I want every item to open in the same kind of editor, so that I learn one way of working and use it everywhere.
- The centre shows the item as a picture I act on; the inspector on the right shows what I selected; the bar at the bottom takes a change I type or say.
- A change asked in the bar is drafted, marked "Drafted by AI", and saved only when I accept it.
- Every picture has a list view with the same content and the same actions, usable with the keyboard alone and by a screen reader.
- Every editor ends with the sections Connections and Settings.
- In wave 1 the pattern serves the ontology, the data source and the dataset; each later type of item arrives in it.

Refs: FR-WSP-19, FR-WSP-11, NFR-UXA-01 to NFR-UXA-03.

Pages: B-10, B-31, B-33, B-60.

### US-159 Export and import a definition — W1
As a Builder, I want to export an item as a file and import it elsewhere, so that work done once can be reused.
- I export one item, or one domain product with the items connected to it; the file holds definitions only: no row, no credential, no name of my organization.
- I import a file into a workspace; it arrives as a draft, and I set its bindings and connections there.
- A file that does not match its schema, or whose schema version the product does not know, is refused with the reason.
- The schema of each type of definition is published with the product and versioned.
- A domain product exported, imported into an empty workspace and bound to the same data passes the same tests.
- No build, branch or setting exists for one client: what differs between clients is the definitions they hold.

Refs: FR-WSP-20, FR-WSP-21, NFR-PRT-06, NFR-UXA-01 to NFR-UXA-03.

Pages: B-62, B-02.

### US-174 Link a workspace to a Git repository — W6
As an Administrator of a workspace, I want its definitions committed to our repository, so that their history is kept where we keep our code.
- I connect the workspace: Git provider, repository, branch, folder, access token; "Test connection" checks it before it is saved.
- The first sync commits what is Live or published; then each release, approval or publication commits the definition of its item, in the name of the person who approved.
- The page lists every item with its Git status — Synced, Uncommitted, Excluded —, its version and the date of its last sync; a sync history shows each commit.
- Client rows, credentials, knowledge items and data sources are never synced.
- "Disconnect workspace" leaves the repository as it is. A sync that fails says why and can be retried.
- Connecting, disconnecting, each sync and each failure are audited.

Refs: FR-WSP-22, NFR-UXA-01 to NFR-UXA-03.

Pages: B-61.

### US-193 Changes from the repository — W9
As an Owner, I want a change made in the repository to reach me as a proposal, so that nothing enters the product without approval.
- A commit on the linked branch shows the items it touches with the Git status "Update required".
- Each change arrives as proposals; I approve or reject them; nothing goes Live by itself.
- A change that conflicts with a draft is shown side by side.

Refs: FR-WSP-23, NFR-UXA-01 to NFR-UXA-03.

Pages: B-61, G-02.

### US-195 Export an ontology in an open standard — W1
As an Owner, I want to export my ontology as OWL, so that any tool that reads ontologies can read ours.
- From a Live release I export the ontology as OWL 2 in one Turtle file: domain products, concepts, properties, relationships, "is a", "equivalent to", labels, other names, definitions and states, with version, owner and release date.
- The file holds no client row, no binding and no credential; a property restricted for me is absent from my file.
- The file passes an OWL 2 validator, and importing it into an empty ontology gives back the same concepts, properties, relationships and states.
- The export is audited: who, which release, when.

Refs: FR-WSP-24, FR-CAP-04, FR-DAT-21, NFR-UXA-01 to NFR-UXA-03.

Pages: B-18.

---

## E2 — Knowledge and capture

### US-010 Propose by sentence, voice, document and ontology file — W0
As a Builder, I want the capture of Ontaix v1 unchanged, so that nothing I rely on is lost.
- The v1 acceptance tests for sentence, voice, document and ontology import pass in V2, except that a file dropped on the canvas, a document or an ontology file, opens the Import page on its File step with the file chosen, and the person confirms there.
- Capture lives in the ontology editor: the proposal bar on the canvas, and the Import page opened from the Model menu.
- Documents keep entering through the Import page until knowledge items exist (wave 2, US-012).
- What a dropped or chosen file is — a document or an ontology file — is detected from the file, not asked first (v1 rule).

Refs: FR-CAP-01 to FR-CAP-04, FR-CAP-11 to FR-CAP-13.

Pages: B-10, B-08.

### US-011 Upload a recording to knowledge — W2
As a Builder, I want to upload a workshop recording to a knowledge item, so that the experts' words are kept once and reused.
- I create a knowledge item in my workspace and upload or record; I see each file's status, can leave the page, and am notified when it is read.
- The transcript shows speakers and times; I map each speaker to a person or a role.
- The recording is kept until every statement from it is approved, rejected or discarded, then deleted; our policy can shorten this.
- A knowledge item has a Topic that I write when I create it; it cannot be created without one.
- The reading of a file is a durable job: it survives a restart, resumes at its last finished step, and no model call is paid twice.

Refs: FR-KNW-01, FR-KNW-02, FR-CAP-05, FR-CAP-07, NFR-REL-03, NFR-UXA-01 to NFR-UXA-03.

Pages: B-20, B-21.

### US-012 Upload transcripts and documents to knowledge — W2
As a Builder, I want to upload a transcript or a document, so that I can use any meeting tool and any file.
- VTT, SRT, DOCX and TXT with speaker labels are read with speaker and time; a file without labels is accepted and marked "speaker unknown".
- Documents are read as a whole, as in v1; dropping one on an ontology's canvas adds it to the knowledge connected to that ontology.
- A file that cannot be read says why, and the other files are not blocked.
- Each file is checked from its bytes, limited in size and scanned before it is read; it is stored encrypted and removed when our retention says so.

Refs: FR-KNW-02, FR-CAP-03, FR-CAP-06, NFR-SEC-07, NFR-UXA-01 to NFR-UXA-03.

Pages: B-21, B-10.

### US-013 The digest: statements with their evidence — W2
As a Builder, I want the material turned into clear statements, so that I can check what was understood before an ontology uses it.
- The digest lists concepts with definitions, relationships, properties, process steps, rules and metrics, each with the sentence, the speaker and the minute, or the page.
- Statements that say the same thing are merged; statements in conflict are marked.
- I can discard a statement or correct its wording; the original sentence stays as evidence.
- A summary shows statements by type, conflicts and the sentences by result: used, no fact, off topic.
- A rule or a metric heard in the material stays a statement of the digest. It becomes evidence when a builder writes that rule or that metric; the digest never creates one by itself.
- A sentence of the material that reads like an instruction to the system is kept as text and changes nothing: what is read is data, never a command.

Refs: FR-KNW-03 to FR-KNW-05, FR-CAP-08, FR-CAP-14, NFR-SEC-04, NFR-UXA-01 to NFR-UXA-03.

Pages: B-22.

### US-014 Conflicts and duplicates — W2
As a Governor, I want conflicts raised as their own proposals, so that two meanings never enter the model unnoticed.
- One label with two definitions, one definition under two labels and contradicting relationships are each detected on the test knowledge.
- A conflict shows both sides with their evidence and offers: keep one, keep both under distinct names, or reject both.
- A probable duplicate offers "same as" before a new concept is created.

Refs: FR-CAP-09, FR-CAP-10, NFR-UXA-01 to NFR-UXA-03.

Pages: B-22, B-10, G-02.

### US-015 Connect an ontology to knowledge — W2
As a Builder, I want my ontology to generate its business concepts from a knowledge item, so that modelling starts from what people said.
- I connect the ontology to the knowledge item; once the connection is approved, proposals arrive in the ontology's Changes.
- Existing concepts are reused, new ones are placed in a domain product, and each proposal shows who said what and when.
- Nothing enters the ontology until its Owner approves, even when that Owner made the connection or added the material (D-111).

Refs: FR-KNW-06, FR-KNW-07, FR-WSP-05, NFR-UXA-01 to NFR-UXA-03.

Pages: B-23, B-19, B-10.

### US-016 Add material later — W2
As a Builder, I want to add a new transcript to a knowledge item later, so that the ontology keeps learning.
- Every ontology connected to it receives only the new proposals.
- A statement already approved, rejected or discarded for an ontology is not proposed to it again.

Refs: FR-KNW-08, NFR-UXA-01 to NFR-UXA-03.

Pages: B-21, B-23.

### US-017 One knowledge, several ontologies — W2
As a Builder, I want one knowledge item to feed two ontologies, so that we upload once.
- Each ontology receives its own proposals; the knowledge item shows what each one made of it.
- The material itself is readable only by the roles of its workspace; others see the evidence excerpt of the proposals they can see.

Refs: FR-KNW-06, FR-KNW-09, FR-KNW-10, NFR-UXA-01 to NFR-UXA-03.

Pages: B-23.

### US-018 The transcript beside its statements — W2
As a Builder, I want to read the transcript and what was understood from it side by side, so that I can check one against the other.
- The left pane shows the transcript as received, with speakers and times, or the document with its pages; the right pane shows the statements by type.
- Selecting a statement shows its sentence; selecting a sentence shows its statements.
- The material is never changed, whatever I do to the statements.

Refs: FR-KNW-11, NFR-UXA-01 to NFR-UXA-03.

Pages: B-22.

### US-019 Change knowledge by asking — W2
As a Builder, I want to correct the statements in my own words and see the change before it applies, so that nothing changes without my agreement.
- In the bar I ask to reword, merge, split, delete or add; the answer is the change, before and after, marked "Drafted by AI", with Apply and Cancel.
- Nothing is applied until I choose Apply.
- A statement I add keeps my own sentence as its evidence.
- The bar changes this knowledge item only, and only Builders of its workspace can use it.

Refs: FR-KNW-12, NFR-PRV-05, NFR-UXA-01 to NFR-UXA-03.

Pages: B-22.

### US-182 Versions of knowledge — W2
As a Builder, I want every version of the statements kept and one version in use, so that I can go back and always know what the ontologies read.
- Each applied change creates a version with its number, date, author and reason; I open any version and compare two.
- The latest version is in use by default. "Use this version" on an earlier one keeps it in use; a notice says when a newer version exists.
- Connected ontologies read only the version in use.
- Changing the version in use changes no ontology: an open proposal with no statement behind it becomes superseded; an approved element stays and its Owner is told.
- When a file is deleted for retention or erasure, its sentences leave every version.

Refs: FR-KNW-13 to FR-KNW-16, NFR-UXA-01 to NFR-UXA-03.

Pages: B-24, B-22.

### US-207 Read a file sentence by sentence — W2
As a Builder, I want to open a file and see what each sentence gave, so that I can check that nothing was missed and nothing was made up.
- A file opens exactly as received, sentence by sentence, with speaker and time, or page and paragraph.
- Each sentence has one result: Used, with the types of its statements; No fact; or Off topic. The page gives the count of each, and the counts add up to the sentences of the file.
- I filter on a result. Runs of sentences with the same result that no statement uses are folded, and I open them.
- Selecting a sentence that is used shows its statements; I add a statement from any sentence.
- No statement has an off-topic sentence as its evidence. On the scripted workshop no statement comes from a planted side talk, and at most 2 in 100 sentences on topic are marked Off topic.
- Changing the Topic in the Settings of the item reads the material again and creates a version.

Refs: FR-KNW-17, FR-KNW-23, FR-KNW-12, NFR-UXA-01 to NFR-UXA-03.

Pages: B-21, B-60.

### US-208 The parts of a statement, its checks and its question — W2
As a Builder, I want each statement broken into its parts with where each comes from, so that what is generated from it is exact.
- A statement holds one fact and shows the parts of its type, each with its value and its origin: Said, Inferred or Not said.
- A required part that was not said, or a vague word, stays empty and raises a question that names the part; the statement is "With a question". Nothing is filled by a guess.
- I answer the question in a field named after the part; the answer is saved as a statement under my name and makes a new version. Filling the part in the rule, the step or the concept built from the statement closes the question as well.
- The inspector shows the confidence with its four checks, each Passed or Failed: Quote in the material, Names and numbers in the quote, Second reading, Required parts. High: four pass. Medium: one fails. Low: two fail, or the second reading did not find the statement.
- A statement without a quote is not kept. On the reference material a statement marked High is right 97 times in 100.
- The inspector has one order: type and statement, Prepared for, Parts, Confidence, Evidence, Question; the actions are Answer, Correct wording, Discard.

Refs: FR-KNW-18, FR-KNW-19, FR-KNW-20, FR-KNW-13, NFR-UXA-01 to NFR-UXA-03.

Pages: B-22.

### US-209 What is prepared for each item — W2
As a Builder, I want to see what a knowledge item prepared for the ontology, the process and the business logic, so that I know what will be generated before I generate it.
- The section Summary comes after Material and Statements. It has one card for each type of item that reads the statements: Ontology, Process, Business logic.
- Ontology lists the concepts, relationships and properties; Process lists the steps in order, each with its concept, from, to, role and trigger; Business logic lists the rules and the metrics.
- Each card gives the number of statements behind it, and the counts add up to the statements of the version in use.
- A card starts the item — New ontology, New process — or opens the one that exists; nothing is created without me.

Refs: FR-KNW-21, FR-KNW-09, FR-KNW-07, NFR-UXA-01 to NFR-UXA-03.

Pages: B-25.

### US-210 Listen to the words behind a statement — W2
As a Builder, I want to hear the seconds of a recording behind a statement, so that I approve what was said and not what was understood.
- For a recording that the platform transcribed, the quote of a statement plays from its first second.
- A fifth check, "Heard clearly", joins the four of the confidence; a passage heard with a low confidence is marked in the transcript.
- The names of the model and of the organization are given to the speech step as a phrase list.
- The recording is kept until every statement from it is approved, rejected or discarded, then deleted; the policy of the organization can shorten this, and the page says when the recording is gone.

Refs: FR-KNW-22, FR-CAP-07, NFR-UXA-01 to NFR-UXA-03.

Pages: B-22.

### US-204 The verdict of the data on each statement — W2
As a Builder, I want each statement checked against the data, so that I know what people said that the data does not show.
- Statements has a column Data: Confirmed, Contradicted with its number of records, or No data.
- Confirmed means: for a concept, a table holds it; for a property, a column; for a relationship, a join; for a rule and a metric, the measure can be computed; from wave 4, for a process step, the order is followed.
- Contradicted opens the records that do not agree, within my rights.
- The verdicts are computed again when a release of a connected ontology goes Live, once a day, and when I press Run check; the page says when they were computed.
- On the reference data every verdict equals the truth file.

Refs: FR-KNW-24, NFR-UXA-01 to NFR-UXA-03.

Pages: B-22.

---

## E3 — Model and proposals

### US-020 One inspector for a concept — W0
As a Builder, I want everything about a concept in one fixed panel, so that I never hunt for a window.
- Selecting a concept fills the inspector on the right; no panel floats over the canvas.
- The inspector shows definition, properties, relationships, data, rules, metrics, processes, agents, history and evidence, in sections that are all open; I can fold one, and the panel remembers it.
- Sections whose server side is not yet delivered are absent, not empty.
- From a section I change a definition, a property or a relationship; my change is a proposal for the owner. The client's data is never edited from here.
- One ⋯ menu in the header of the inspector holds every action on the concept — grow a concept from it, lineage, expand, rename, move to a domain product, delete — and there is no row of buttons (the owner's requirement in v1).
- With nothing selected, the inspector shows the ontology and its domain products. There I add a domain product, rename it, change its colour or delete it; each is a proposal. In wave 0 a domain product has no owner field, free text or other: its owners are set and changed from wave 1, as owner groups (US-151).
- The sections that hold elements — Properties, Relationships, States, Rules, Metrics — have a "+"; a click on a row opens its form in place. The States section shows, for each state, the step that leads to it, its value in the data and its records.

Refs: FR-MOD-02, FR-MOD-06, UX specification section 5, FR-MOD-12.

Pages: B-10.

### US-021 The panel of a concept on pointing — W0
As any user of the canvas, I want the panel of a concept beside it when I point at it, so that I learn without clicking.
- The card appears after 300 ms, never covers the concept, opens on the side with more room, stays while the pointer is on the concept or on the card, and disappears when I leave both.
- It shows the same panel as the inspector, for reading: the same sections and rows, no menu and no action. It does not open for the concept the inspector already shows.
- Pointing at a concept also lights its neighbourhood and dims the rest, as in v1; a click keeps it lit and fills the inspector.

Refs: FR-MOD-07, FR-MOD-08.

Pages: B-10.

### US-022 Review changes — W0
As an Owner, I want every pending change in one list with its evidence, so that I approve quickly and safely.
- The Changes tab lists proposals with type, origin and evidence; I approve or reject one, a branch or all.
- A proposal that waits for another approval shows it and who can give it: in wave 0 the second approval of four-eyes and a decision only a Governor takes. The sensitive changes that need a Governor's second approval are a criterion of US-006 (wave 1).
- With four-eyes on, I cannot give the required approval on my own proposal, and the reason is stated.
- With four-eyes off, I may approve my own proposal in Changes, as in v1. From wave 1, one action proposes and approves a change an Owner composed (US-200).
- What a model or a file produced — the drafts of a sentence I taught on the canvas, the suggestions of Expand, the proposals of an imported ontology file — waits here for my approval, even when I started it. Approve all makes it one click (D-111). The bindings of discovery (US-032) and the proposals from knowledge (US-015) wait the same way from their waves.
- A proposal drafted by AI carries the label "Drafted by AI" until a person approves it.
- I can edit the draft of an open proposal — its label or its action — before I decide; that needs no new approval.

Refs: FR-MOD-02, FR-MOD-04, FR-MOD-05, NFR-PRV-05.

Pages: B-10.

### US-025 Everything v1 did with the model — W0
As a Builder, I want the canvas and model functions of v1 unchanged in the new layout, so that I keep every tool I already use and lose none in the move.
- Live growth by division, focus, arrange, zoom, full screen, multi-select, a relationship made by dropping one concept on another, grow a concept, expand a concept with suggestions of the model, the lineage of a concept, move to a domain product, domain products, deletion with impact, emptying a model, several ontologies (the companies of v1) and export pass their v1 acceptance tests in V2. Expand differs from v1: it asks Depth and Focus, and its suggestions arrive as open proposals in Changes, never in a dialog (FR-MOD-02).
- Their controls live in the canvas toolbar, the inspector, the page header and the command menu, never in a floating card. The place of each one is the table of UX specification section 13.
- After the upgrade of a v1 database, each organization has one workspace, and each of its companies is an ontology in it, with its name, its description and every concept in its domain product. The company cell is gone, and a concept that was born from it is a top-level concept.
- Workspaces opens on that workspace. Its page lists the ontologies, and New ontology replaces "Add a company" of v1: a name, what it describes, and a start that is empty or an ontology file.
- In wave 0 an organization that the operator creates receives its first workspace at once, as the upgrade gives one to an organization of v1. From wave 1 a new organization starts with none, and its Administrator creates the first (US-150).
- A concept taught from another is born from it by division, as in v1. A concept with no parent appears directly in the region of its domain product (D-104). The starter vocabulary of v1 is not carried: a new ontology receives only what someone said, typed or imported.
- The canvas is drawn by the renderer of v1 from the design tokens: matte spheres in the colour of their domain product, an element waiting for approval drawn lighter with "awaiting approval" under its name, a green rim on approval, a red fade on rejection, and no glow, halo, ring or particle (UX specification section 2).
- In wave 0 an ontology holds what v1 held: domain products, concepts, their properties and their relationships. States and transitions join it in wave 2 (US-028, US-029), and so do rules and metrics (US-050, US-060).

Refs: FR-MOD-01, FR-MOD-08, FR-MOD-11 to FR-MOD-14, FR-MOD-16.

Pages: B-02, B-09, B-10, G-08.

### US-023 Search and history — W1
As any user, I want to find any element and see how it changed, so that I trust what I read.
- Search returns concepts, relationships, rules, metrics, processes and agents by label, alias or definition.
- Any element shows its history, and any two versions of a domain product can be compared.

Refs: FR-MOD-09, FR-MOD-10, NFR-UXA-01 to NFR-UXA-03.

Pages: B-10, G-05, and the command menu.

### US-024 Suggest a change from an app — W3
As a Member, I want to suggest a correction, so that the model improves from daily work.
- From a concept or an answer I write a suggestion; it enters the owner's queue with my name.
- I am told when it is approved or rejected, with the reason.

Refs: FR-MOD-15, NFR-UXA-01 to NFR-UXA-03.

Pages: U-08, U-02, G-02.

### US-027 Retire an element without breaking anyone — W3
As an Owner, I want to retire a metric, a rule or a concept on an announced date with its replacement, so that the apps, agents and people who use it have time to move.
- I deprecate the element with a date and, where one exists, its replacement; it keeps working until the date and shows the status Deprecated everywhere.
- Everyone who uses it is told: the Builders of the apps that show it, the Owners of the agents that read it, the people whose personal agents watch it, and gateway clients, by a notice in each response.
- A release that removes it before its date is refused while a Live app or agent still uses it; after the date, it leaves the next release.
- The notices to agents and personal agents start with them, in wave 3.

Refs: FR-MOD-22, FR-REL-04, NFR-UXA-01 to NFR-UXA-03.

Pages: B-10, B-14, B-15, B-16, B-18, U-04.

### US-028 States of a concept — W2
As an Owner, I want each record of a concept to have one state from a list I approve, so that everyone reads the same status.
- Discovery proposes a state list when a column holds few values that repeat; I see the values and the number of records in each.
- I approve, rename and order the states; the list is released with its domain product.
- A value mapped to no state is counted and shown.
- Where the data source keeps no history, Ontaix records each change of state it sees, with a hashed record identifier and no other content, from the day the list goes Live.

Refs: FR-MOD-01, FR-MOD-23, FR-MOD-24, FR-MOD-26, NFR-PRV-01, NFR-UXA-01 to NFR-UXA-03.

Pages: B-10, B-11.

### US-029 Transitions between states — W2
As an Owner, I want to say which changes of state are allowed, so that the model holds how work moves.
- A transition goes from one state to another state of the same concept, with an optional role, rules and system.
- A transition is proposed and approved like any other element, and is released with its domain product.
- Rules, metrics and transitions name concepts, properties and states only: binding the concept to another dataset leaves every one of them passing.
- The States section of the concept's inspector shows its states in order, each with the transition that leads to it, and its transitions with their role, rules and system.

Refs: FR-MOD-01, FR-MOD-25, NFR-PRT-05, FR-MOD-06, NFR-UXA-01 to NFR-UXA-03.

Pages: B-10.

### US-200 Add from the canvas — W1
As a Builder, I want a "+" on what I point at, so that I add the next element where it belongs.
- Pointing at a concept shows one "+" at its top right. It opens one menu: a search field, then what can be added there, by kind — Model (Concept, Relationship, Property, State), Business logic (Rule, Metric), Automation (Agent) — each from the wave where it exists.
- The row under the pointer is previewed on the canvas as a proposal; choosing it opens its small form, and Propose sends it like any other proposal.
- The new element is linked to the element I started from and placed by the canvas.
- What I can read I can change where I read it: on the picture, in the inspector or in the bar, and the three ways give the same proposal.
- Renaming an element first shows its impact: the items that use it and who approves; the items follow the new name and the bound value does not change.
- When four-eyes does not apply and I am an Owner of what my proposal touches, one action proposes and approves a change I composed myself — on the canvas, in the inspector or in the bar, and from wave 2 a rule or a metric on its page — and both are recorded (D-088).

Refs: FR-MOD-28, FR-WSP-19, FR-MOD-11, FR-MOD-02, NFR-UXA-01 to NFR-UXA-03.

Pages: B-10.

### US-205 Resolve the gaps between what people said and the data — W2
As an Owner, I want one list of the gaps of my ontology, so that I decide each one and nothing changes silently.
- The ontology has a section Conformance, after Data: the statements the data contradicts, the statements in conflict, the open questions of the knowledge items and the questions from the data, each with its type, its figure, its status and its owner.
- A question from the data names what was found: a state value nobody named, a table much used outside the model, one metric computed in two ways and, from wave 4, a transition that is not designed.
- I resolve a contradicted statement in one of three ways: the statement is right, the statement is wrong — it opens a proposal — or the data is wrong — it adds a check on the dataset.
- I answer a question — my answer becomes a statement under my name — or mark it not relevant, with a reason.
- A gap that waits for me is in my Inbox; the side panel of the ontology shows how many are open.

Refs: FR-MOD-27, FR-KNW-19, FR-KNW-24, FR-GOV-02, NFR-UXA-01 to NFR-UXA-03.

Pages: B-27, G-02.

---

## E4 — Data

### US-030 Register a data source safely — W1
As an Administrator, I want to connect a client database read-only, so that Ontaix can read without any risk to it.
- I create the data source as an item of a workspace, in a page of three steps: connection, scope, limits. The Scope step creates its first dataset; the last step connects the data source.
- "Test connection" reports reachability, sign-in, visible schemas and any write privilege as a warning I must acknowledge.
- The password is never shown again and never stored in the application database.

Refs: FR-DAT-01 to FR-DAT-04, FR-DST-02, NFR-UXA-01 to NFR-UXA-03.

Pages: B-30, B-31.

### US-031 Protect the client's production — W1
As an Administrator, I want limits on what Ontaix may ask of a data source, so that it never slows our systems.
- I set timeout, row limit, concurrent queries, time windows, daily budget and a replica address.
- Pause cancels running queries and refuses new ones within 5 seconds.
- A test proves each limit is enforced.
- A query on one data source runs whole in that data source. A query across data sources runs only when its plan keeps the rows to move within the limit; a refused plan says why.
- Every statement sent to a data source is one read-only SELECT that the policy engine has parsed, checked against the release, planned and limited; anything else is refused before it leaves Ontaix.
- When the data source cannot be reached, the pages that need it say so, with the time it was last reached, and the rest of the product keeps working.

Refs: FR-DAT-05, FR-DAT-18, NFR-SEC-05, NFR-REL-04, NFR-UXA-01 to NFR-UXA-03.

Pages: B-30, B-31.

### US-032 Discover bindings — W1
As a Builder, I want the system to propose where each concept lives in the data, so that binding takes minutes.
- I connect my ontology to a dataset and start discovery on its tables; I see progress and can leave.
- One run proposes the bindings of every concept of the ontology at once; I do not bind concept by concept.
- Proposals name table, column and join with confidence and the checks behind them. Where a column holds few values that repeat, discovery proposes a state list (from wave 2).
- On the reference data, discovery proposes at least 90% of the planted bindings (proof P1).
- The run is a durable job: when a worker dies it resumes at its last finished step, and no query and no model call is repeated.
- The proposed bindings wait as open proposals for an explicit approval, even when the Owner started the run (D-111).
- Each organization has its own engine store: a run of one organization never reads or writes the store of another, and the isolation test covers it. The same holds for whatever implementation the engine decision keeps (D-186).
- Discovery calls the engine only through our interface in `packages/engine`: no module of the API or the Studio names a type or a call of the engine itself, and a test proves it.

Refs: FR-DAT-06, FR-DAT-07, FR-WSP-05, NFR-REL-03, FR-MOD-02, NFR-SEC-01, NFR-PRT-02, NFR-UXA-01 to NFR-UXA-03.

Pages: B-31, B-11, B-12.

### US-033 Approve bindings with their checks — W1
As an Owner, I want to see the quality of the data before I accept a binding, so that I never bind blind.
- Each binding shows row count, fill rate, key uniqueness, orphan rate and freshness against thresholds.
- A failed threshold is visible and must be acknowledged with a reason.
- I approve in one action all the bindings that passed their checks, and I open only those that failed or that offer two candidates.
- Where discovery found nothing, I choose the table and the column myself, and the same checks run.
- In version 1 a concept takes its data from one table or view of one data source.
- The checks are stored as aggregates — counts, rates and times. No row of the client is stored.
- The inspector of a concept shows its binding — data source, table and column — with the result of each check, or "No data behind it" when it has none.

Refs: FR-DAT-06 to FR-DAT-08, NFR-PRV-01, FR-MOD-06, NFR-UXA-01 to NFR-UXA-03.

Pages: B-11, B-12, B-10.

### US-034 See coverage — W1
As an Owner, I want to see which parts of my model have data behind them, so that I know what can be answered.
- The model shows a coverage overlay; the Catalog lists coverage per domain product.
- A concept without data reads "no data behind it" everywhere it appears.

Refs: FR-DAT-09, S6, NFR-UXA-01 to NFR-UXA-03.

Pages: B-10, B-11, G-05.

### US-035 Follow lineage — W1
As a Governor, I want to follow a column to the people it reaches, so that I can judge the impact of a change.
- From a column, a property, a concept, a rule or a metric I see the full path and who used it in a period.

Refs: FR-DAT-10, FR-GOV-04, NFR-UXA-01 to NFR-UXA-03.

Pages: G-07.

### US-036 Survive a schema change — W1
As an Owner, I want to be told when the data source changes under my model, so that nothing breaks silently.
- A removed or retyped column bound to my model opens a proposal, blocks dependent releases and marks Live items "at risk".
- I am notified with the list of metrics, rules, agents and groups affected (proof P3).
- A binding whose data is older than its threshold marks dependent answers and metrics "data may be late", with the time of the last row.

Refs: FR-DAT-11, FR-DAT-12, FR-REL-09, NFR-UXA-01 to NFR-UXA-03.

Pages: B-31, G-09, G-02.

### US-037 Work on top of an existing ontology — W1
As a Builder, I want to import an ontology we already have and map it, so that we do not model twice.
- I import a file; each element is proposed as new or as equivalent to an existing concept.
- A later import of a newer file shows only what changed.

Refs: FR-DAT-15, FR-CAP-04, NFR-UXA-01 to NFR-UXA-03.

Pages: B-08.

### US-039 Remove a data source — W1
As an Administrator, I want to remove a data source knowingly, so that nothing depends on it by surprise.
- The impact is shown first; once approved, its bindings go and dependent elements read "no data behind it".

Refs: FR-DAT-17, FR-MOD-11, NFR-UXA-01 to NFR-UXA-03.

Pages: B-31, B-60.

### US-180 A dataset from the tables I choose — W1
As a Builder, I want to choose the tables and columns an ontology may read, so that a model sees only the data meant for it.
- The Scope step of a new data source creates its first dataset from the tables and columns I select: it adds no step.
- I create another dataset on the same data source from New › Dataset, for another perimeter.
- The dataset editor shows its tables with their columns and, for each column, the property bound to it and whether it is restricted.
- A dataset stores no row; a query on it runs at its data source, inside its limits.
- An ontology binds its concepts to the tables of a dataset, never to a data source directly; one dataset can serve several ontologies.

Refs: FR-DST-01 to FR-DST-04, FR-DST-06, FR-WSP-05, NFR-UXA-01 to NFR-UXA-03.

Pages: B-30, B-32, B-33.

### US-181 Change a dataset safely — W1
As a Builder, I want every change to a dataset kept and reversible, so that I can correct a mistake without breaking a model.
- Each saved change creates a version; I open, compare and restore any version.
- Removing a table or a column that a binding uses shows the bindings, rules and metrics affected before I confirm.
- Once confirmed, the dependent elements are marked "at risk" and the releases that depend on them are blocked, as for a schema change.

Refs: FR-DST-05, FR-DAT-11, NFR-UXA-01 to NFR-UXA-03.

Pages: B-33.

### US-038 Competing definitions from query history — W6 (Should)
As a Governor, I want to see where teams compute the same metric differently, so that we can agree on one.
- Where a query history exists, families of similar measures are listed with the gap between them on current data.
- The list is the section Query history of the data source, shown only where the data source keeps one. From a family I open a new metric already filled in, or the conflict between two definitions.

Refs: FR-DAT-16, FR-MET-05, NFR-UXA-01 to NFR-UXA-03.

Pages: B-31, B-16.

### US-190 Define a dataflow — W9
As a Builder, I want to prepare data in steps I can read, so that a model can use tables that no single system holds.
- I build the dataflow in its editor: the flow from inputs to outputs, the steps of the selected box in plain words, sample rows with a profile above each column.
- Transformations: select columns, filter rows, join, derived column, aggregate, union; the inputs can come from several data sources.
- A JSON view shows the same definition and is validated as I type; a dataflow holds no free SQL.
- Every saved change creates a version I can open, compare and restore.

Refs: FR-DFL-01, FR-DFL-02, FR-DFL-05, FR-DFL-06, FR-DFL-08, NFR-UXA-01 to NFR-UXA-03.

Pages: B-34, B-35.

### US-191 Refresh and store — W9
As an Administrator, I want a dataflow to refresh on a schedule and store its result under our rules, so that we decide the load on our systems and what is kept.
- A refresh runs on its schedule, inside the time windows of each data source; the new tables replace the old ones in one step, and a failed refresh leaves the previous tables.
- The result is stored as Apache Iceberg tables in an area of our organization, only when our data policy allows stored rows.
- Restricted properties and row-level security apply to stored tables as to live ones.
- Quotas limit the number of dataflows, the stored size and the refreshes per day.
- The data map, retention and erasure cover the stored tables.

Refs: FR-DFL-03, FR-DFL-04, FR-DFL-05, FR-DFL-07, NFR-UXA-01 to NFR-UXA-03.

Pages: B-35, G-19.

### US-192 A dataset on a dataflow — W9
As a Builder, I want to move a dataset from a live connection to a dataflow, so that a model keeps working when the data is prepared first.
- A dataset is live on a data source or loaded by a dataflow; I switch from one to the other.
- No binding changes when I switch; every rule and metric still passes.

Refs: FR-DST-07, NFR-UXA-01 to NFR-UXA-03.

Pages: B-33.

### US-201 Start an ontology from a dataset — W1
As a Builder, I want a first model proposed from our data, so that I do not start from an empty page when no workshop took place.
- New ontology offers four starts: Empty, Knowledge (from wave 2), Dataset, Ontology file. With Dataset I choose the datasets to read.
- Discovery proposes concepts, properties, relationships and state lists found in the tables, named with the words of the system; each proposal shows the table, the column and the figures it comes from.
- A proposal from data has no definition, no reason and no role: the page says they come from people. No rule is proposed from a pattern.
- Everything is a proposal that an Owner approves; nothing enters the model by itself.
- On the reference data the proposals hold at least 90% of the planted concepts and relationships.

Refs: FR-DAT-22, FR-DAT-06, FR-MOD-24, NFR-UXA-01 to NFR-UXA-03.

Pages: B-09, B-12.

### US-203 The measures our reports already use — W2
As a Builder, I want the measures of our BI model as proposals, so that the metrics of the ontology start from what the business already trusts.
- I register the semantic model of a BI tool as a data source; version 1 reads the semantic models of Power BI.
- Its measures arrive in Business logic as proposals, each with the report it is read from and its definition in the tool.
- Each is compared with the model: the same as a metric — I link it; in conflict with a rule or a metric — I open the conflict, with the figures of both; new — I write the metric from it.
- A metric written from a measure is certified by an Owner like any other; the measure stays as its evidence.

Refs: FR-DAT-19, FR-MET-01, NFR-UXA-01 to NFR-UXA-03.

Pages: B-14, B-30.

---

## E5 — Release

### US-040 Send a domain product to Test — W1
As a Builder, I want to freeze a candidate and run its checks, so that the owner can release with evidence.
- The Release page lists what changed since Live, in business words.
- "Send to Test" freezes the snapshot and starts the checks; each check shows result, time and evidence.
- The impact lists what depends on each change: metrics, rules, agents, apps with their audiences, and the ontologies that reuse a changed concept.
- A candidate that failed a check, or that is no longer wanted, goes back to draft in one action; it stays in the history with the status Retired and no Live date.

Refs: FR-REL-01 to FR-REL-04, FR-REL-08, NFR-UXA-01 to NFR-UXA-03.

Pages: B-17, B-18.

### US-041 Go Live — W1
As an Owner, I want to release only what passed, so that people and agents never read something untested.
- Live is enabled only when every check passed and the required approvals are present.
- A failed check cannot be overridden.
- After Live, every read resolves to the new release at once.
- An open conflict blocks only the element it touches: the release goes Live without that element, and its notes name the conflicts left open.

Refs: FR-REL-05, FR-REL-06, S5, NFR-UXA-01 to NFR-UXA-03.

Pages: B-18.

### US-042 Roll back — W1
As an Owner or a Governor, I want to return to the previous release in one action, so that a mistake is short.
- Rollback asks for a reason, is audited and takes effect on the next read.

Refs: FR-REL-07, NFR-UXA-01 to NFR-UXA-03.

Pages: B-18, G-06.

### US-043 Compare releases — W1
As an Auditor, I want to compare two releases, so that I can state exactly what changed and who approved it.
- The comparison lists added, changed and removed elements with their approvals.

Refs: FR-REL-10, NFR-UXA-01 to NFR-UXA-03.

Pages: B-18, G-06.

---

## E6 — Rules

### US-050 Write a rule as a sentence — W2
As a Builder, I want to state a rule in words and see it run, so that the business can read what the system checks.
- I start in the ontology, section Business logic, tab Rules.
- I type the sentence; I receive the structured rule, the query the platform compiled from it, today's count and the number of records it cannot evaluate.
- I add at least one case that must match and one that must not, from real rows or values.
- I cannot send the proposal while a test case fails.

Refs: FR-RUL-01, FR-RUL-02, FR-RUL-10, NFR-UXA-01 to NFR-UXA-03.

Pages: B-14, B-15.

### US-051 Approve and run a rule — W2
As an Owner, I want to approve a rule with its tests, so that it runs the same way every time.
- I see sentence, structure, query, count and tests on one page.
- When I wrote the rule myself and four-eyes does not ask for another person, I approve it from that page, in one action.
- Once Live it runs on schedule; each run stores count, keys, the records it could not evaluate and the release.
- "Not evaluated" is shown beside the matches, with the property that was missing.
- New matches emit an event.
- I see the result as a trend and broken down by any bound property of the concept.
- The Rules section of a concept's inspector lists the rules that name the concept, each with its status; a click opens the rule.

Refs: FR-RUL-03, FR-RUL-04, FR-RUL-06, FR-RUL-07, FR-RUL-09, FR-RUL-10, FR-MOD-06, NFR-UXA-01 to NFR-UXA-03.

Pages: B-15, G-09, B-10.

### US-052 Change a Live rule — W2
As an Owner, I want to see what a change would do before I accept it, so that I do not surprise the business.
- The proposal shows the records that enter and leave the result on current data.

Refs: FR-RUL-05, NFR-UXA-01 to NFR-UXA-03.

Pages: B-15.

### US-053 What-if on a rule — W6
As an Owner, I want to try another threshold on past data, so that I choose with figures.
- I move a parameter and a period; I see the count and the difference; nothing is saved unless I propose it.

Refs: FR-RUL-08, NFR-UXA-01 to NFR-UXA-03.

Pages: B-15.

---

## E7 — Metrics

### US-060 Define a metric — W2
As a Builder, I want to define a metric from a sentence, so that everyone uses the same calculation.
- I start in the ontology, section Business logic, tab Metrics. A figure with one agreed definition is called a metric everywhere in the product.
- I receive name, definition, formula, unit, the query the platform compiled and today's value, with the records excluded for a missing value.
- I add at least one test with an expected value or bounds.
- The Metrics section of a concept's inspector lists the metrics that name the concept, each with its status and the Certified mark where it has one; a click opens the metric.

Refs: FR-MET-01, FR-MET-02, FR-MOD-06, NFR-UXA-01 to NFR-UXA-03.

Pages: B-14, B-16, B-10.

### US-061 Certify a metric — W2
As an Owner, I want to certify a metric, so that people know it is the official one.
- A certified metric carries the Certified mark wherever it appears.
- When I wrote the metric myself and four-eyes does not ask for another person, I certify it from its page, in one action.
- A competing definition raises a conflict before certification.

Refs: FR-MET-03, FR-MET-05, NFR-UXA-01 to NFR-UXA-03.

Pages: B-16.

### US-062 One value everywhere — W3
As a Governor, I want proof that a metric is the same for a person, an export and an agent, so that disputes end.
- The same parameters return the same value through Ask, the Metrics page, the CSV export and the gateway (proof P4).
- A value that is stored and still current is served without a query to the data source; it equals a fresh computation.
- A stored value is served only to a caller whose row filter and restricted properties are those it was computed under; the authorization matrix tries every stored value against every scope.

Refs: FR-MET-04, FR-MET-06, FR-MET-08, NFR-UXA-01 to NFR-UXA-03.

Pages: B-16, U-03, U-04.

### US-064 A target and an alert on a metric — W6 (Should)
As an Owner, I want a target and alert thresholds on a certified metric, so that my group is told when the figure leaves the range we agreed.
- On the page of the metric I set a target and, if I wish, a lower and an upper threshold. They are part of the version of the metric: setting them is a proposal that the Owner approves.
- The target shows wherever the value of the metric shows with its trend, in the ontology and in the app.
- When the stored value is refreshed — at least once a day — and crosses a threshold, the owner group is notified once, with the value, the threshold and the definition one click away.
- The platform evaluates the condition; no language model takes part (S2).

Refs: FR-MET-07, FR-USE-07, S2, NFR-UXA-01 to NFR-UXA-03.

Pages: B-16, U-04.

---

## E8 — Process

### US-070 Map a process — W4
As a process owner, I want to draw a process as the states a record goes through, so that the model says how work flows.
- I create the process empty, from a sentence, from the statements of a knowledge item or from the data, and I can draw it by hand; its steps are transitions between the states of one concept or of linked concepts.
- A step has a name, a verb; the first step of a concept creates the record and has no state before it.
- A state or a transition the ontology does not hold yet is proposed to the Owner of its domain product.
- The process is Draft until I submit it for approval; approved, it is Live.
- The editor has three sections: Map, Connections, Settings.
- A state or a transition without data shows "No data" and is excluded from every measure.

Refs: FR-PRO-01, FR-PRO-02, FR-PRO-05, FR-PRO-08, FR-WSP-05, NFR-UXA-01 to NFR-UXA-03.

Pages: B-70, B-71.

### US-071 See the process as it happens — W4
As a process owner, I want to compare the designed process with what the data shows, so that I see where reality differs.
- For a period I choose, Observed shows the records in each state, with the unit; the Metric control shows instead, one at a time, the records of each step or its median duration.
- Three figures summarize the period: Records in period, Conformance, Median duration.
- A deviation — skipped state, rework, a transition that is not designed — is drawn as a dashed bracket with its name and its records, and listed in the inspector of the process with its share and "View records".
- On the reference data every figure equals the truth file.

Refs: FR-PRO-03, FR-PRO-04, NFR-UXA-01 to NFR-UXA-03.

Pages: B-71.

### US-072 From the map to the agents and the actions — W4
As a process owner, I want to see on the map what is automated, so that I know where an agent or an action already works.
- Under a step I read the action that performs it (from wave 5), the rules that must hold and the agent that a trigger starts on the state before it, with when it asks.
- "New agent" on a state, or from the "+" of a step, opens the creation of an agent with that trigger filled in.
- A concept of the ontology lists the processes that use it.

Refs: FR-PRO-06, FR-MOD-06, NFR-UXA-01 to NFR-UXA-03.

Pages: B-71, B-10.

### US-196 See a process on the model — W4
As a Builder, I want to see a process on the concepts of the ontology, so that I know where it lives in the model.
- Show lists the processes connected to the ontology, each with a check; the toolbar says how many are shown.
- Nothing moves and every concept stays. A concept in no shown process is dim.
- A concept that a shown process follows carries its life: its states in order, the last one filled, with the name and the status of the process; a proposed life is dashed.
- A concept that does steps says them under its name; a trigger is written on the relationship it follows.
- The inspector lists the processes shown with their status, their concepts, their roles and their triggers. Show lists only the processes I may open.

Refs: FR-PRO-09, FR-PRO-06, NFR-UXA-01 to NFR-UXA-03.

Pages: B-10.

### US-197 Change between the model and the process view — W4
As a Builder, I want one switch between the model and the process, so that I read the same things in two arrangements without losing my place.
- A two-position switch, Model or Process, is the last control of the canvas toolbar on both views.
- It is one canvas: what is not the selected process leaves, each concept of the process goes to its place with the same shape and the same size, and each line grows in the order of the process.
- The process, my selection and the inspector do not change. Each view has its own address, and Back returns to the other.
- The motion lasts 1.3 seconds. With the Animations switch of the organization off, or the device setting "reduce motion", the change is immediate.
- A process opened from its workspace opens in the process view; Model then opens the model of its ontology with that process shown.

Refs: FR-PRO-10, FR-ADM-01, NFR-UXA-01 to NFR-UXA-03.

Pages: B-10, B-71.

### US-198 Read and change the process view — W4
As a process owner, I want the process drawn like a sentence, so that anyone reads who does what, in which order and what starts it.
- Each concept the process follows stands at the start of its own line and its life runs to the right; only the concepts of the selected processes are drawn, each once.
- A concept that does steps stands above the line, over the steps it does, with one link to each. A concept is a sphere everywhere, and nothing else is a sphere.
- One shape for each kind: state, a milestone, the last one filled; step, a pill on its arrow with its verb; action, a filled tile; rule, a shield; agent, a four-point star; trigger, a tag with a bolt on a grey curve; deviation, a dashed red bracket. A key names the shapes present.
- Under a step, by name: the action that performs it (from wave 5), the rules that must hold, the agent that asks for it and when. Under a state: its name and its figure. What is Draft or proposed is dashed.
- A concept that a trigger starts has a dotted line from its cell to its first step, placed after the state that starts it.
- A concept without data has its line dimmed with "No data" and carries no figure.
- Pointing at a step shows a "+": Step before, Step after, Another path, Rule, Action, Agent. A selected step is changed in a form — Name, Role, Action, Rules, Trigger — and Propose sends the change.
- The inspector of the process lists its steps in order, numbered, each with its concept and what does it or starts it.

Refs: FR-PRO-11, FR-PRO-04, FR-PRO-05, FR-MOD-25, FR-MOD-28, NFR-UXA-01 to NFR-UXA-03.

Pages: B-71.

### US-199 Several processes at once — W4
As a process owner, I want to see several processes of one ontology together, so that I see where one starts a step of another.
- The first control of the toolbar is the list of the processes connected to the ontology, each with its status and a check, then All processes and New process; above seven entries the list starts with a field to find one.
- With several processes checked, each keeps its lines, a Draft is dashed, and a concept that does steps in two processes is drawn once between their lines.
- A trigger between two processes goes from a state on one line to a step on another.
- Choosing another process keeps the mode and the period; the concepts the two share travel to their new place.
- The toolbar holds, in this order: Process, Designed or Observed, Period, Metric, the zoom, the switch Model or Process.

Refs: FR-PRO-12, FR-PRO-08, NFR-UXA-01 to NFR-UXA-03.

Pages: B-71, B-10.

### US-202 A process proposed from the data — W4
As a process owner, I want the process the records really follow proposed to me, so that I start from what happens.
- New process offers four starts: Empty, Sentence, Knowledge, Data. With Data I choose the concept, the period and the share of records a transition needs to be proposed: 1%, 5% (the default) or 10%.
- The proposed process holds the states and the transitions the records followed, each with its records; a step has no verb until a person names it.
- A transition under the share is listed as a deviation, not proposed.
- The process is a Draft; a state or a transition the ontology does not hold is proposed to the Owner of its domain product.
- On the reference data the proposed transitions equal those of the truth file.

Refs: FR-PRO-02, FR-PRO-03, NFR-UXA-01 to NFR-UXA-03.

Pages: B-70, B-71.

---

## E9 — Ask and apps

### US-080 Ask and see why — W3
As a business user, I want an answer with its definition and its query, so that I can trust and reuse it.
- I ask inside an app; the scope is the app's ontologies.
- An answer shows result, definitions, query, release, freshness and the mark Certified or Generated.
- "How this was worked out" opens beside the answer in one fixed order: what was counted, how in plain words, where the data comes from, what to keep in mind, the query.
- The page says that answers are produced by an AI system from the company's approved definitions.
- A follow-up question keeps the context. My row filter applies.
- The rows of a result are shown to me and not stored: the log keeps the question, the mark, the release and the hash of the query.
- Under an answer, Ask offers at most two next questions, taken from the release and not written by a language model: the same result split by a dimension the metric allows, and a certified metric or rule on the same concept.
- The drafted path of Ask and the check that a question can be answered call the engine only through our interface in `packages/engine`, as discovery does (US-032).

Refs: FR-ASK-01 to FR-ASK-03, FR-ASK-07, FR-ASK-08, FR-ASK-12, NFR-PRV-05, NFR-PRV-01, NFR-PRT-02, NFR-UXA-01 to NFR-UXA-03.

Pages: U-02.

### US-081 A clear refusal — W3
As a Member, I want to be told why a question cannot be answered, so that I know what to do next.
- The refusal names the concept without data, the scope limit or the ambiguous term with candidates.
- The question is recorded as demand; the demand list of Governance › Value shows it from wave 3.
- Where data is missing, "Ask the owners to connect it" sends my need to the Owners as a suggestion.

Refs: FR-ASK-04, FR-VAL-04, S6, FR-MOD-15, NFR-UXA-01 to NFR-UXA-03.

Pages: U-02.

### US-082 Flag a wrong answer — W3
As a Member, I want to flag an answer, so that it gets fixed for everyone.
- My flag reaches the Owner with the question, the answer and my reason.
- The Owner turns it into an answer test, a proposal or both; I am told the outcome.
- The flag keeps the question, my reason, the mark, the release and the query hash, never rows; the Owner sees the answer computed again with the Owner's own rights.

Refs: FR-ASK-05, FR-ASK-06, NFR-PRV-01, NFR-UXA-01 to NFR-UXA-03.

Pages: U-02, G-02.

### US-087 The questions an ontology must answer — W3
As a Builder, I want to write the questions the business expects answers to, so that everyone sees how far the model is.
- I list target questions when I create the ontology or later; each becomes an answer test.
- The ontology and the apps connected to it show the coverage: how many are answered with the mark Certified. Governance › Value shows it from wave 3.
- In Test and release I run a target question, check its answer and save it as expected; until then it counts as not answered.
- A target question that cannot be answered says what is missing and is recorded as demand.

Refs: FR-ASK-11, FR-ASK-06, FR-VAL-04, NFR-UXA-01 to NFR-UXA-03.

Pages: B-09, B-17.

### US-084 The metrics of my app — W3
As a business user, I want the certified metrics of my app, so that I follow the same figures as my colleagues.
- I see value, trend, definition, lineage and freshness; I export CSV within the limit.

Refs: FR-USE-02, FR-ASK-10, NFR-UXA-01 to NFR-UXA-03.

Pages: U-03, U-04.

### US-085 What waits for me — W3
As a business user, I want one place with what waits for me across my apps, so that I miss nothing.
- Home and the Inbox show my approvals and the flags that were answered, whatever the app they come from.
- With nothing waiting and no app, the page tells me who can publish an app to me.

Refs: FR-USE-01, FR-USE-07, NFR-UXA-01 to NFR-UXA-03.

Pages: U-01.

### US-086 Read the model — W3
As a business user, I want to look up what a word means in our company, so that I use it correctly.
- Inside an app I browse and search the Live model of its ontologies, read-only, and can suggest a change.
- It opens as a list of words with their meaning; the canvas is a second view.

Refs: FR-USE-06, FR-MOD-15, NFR-UXA-01 to NFR-UXA-03.

Pages: U-08.

### US-088 The page of a record — W3
As a business user, I want to open a supplier, an order or a plant that an answer names and see everything we know about it, so that I understand one case without asking ten questions.
- From a row of an answer, a rule result or a breakdown, I open the record it names.
- The page shows its name, its properties, its related records through the relationships of the model — the first ten of each, with the total — the certified metrics split by it and the Live rules it matched at their last run.
- Everything is computed when the page opens, within my rights, my row filter and the restricted properties; nothing is stored.
- Each figure opens "How this was worked out".
- A concept without data behind it has no record page, and says so.

Refs: FR-USE-09, S1, S3, S6, NFR-UXA-01 to NFR-UXA-03.

Pages: U-11, U-02.

### US-089 Ask for access — W3
As a person who received a link to an app or a page I cannot open, I want to ask for access in one step, so that I do not have to find out who decides.
- The page says what it is and who can grant access, and offers Request access with a reason.
- The request reaches the Administrators who can add me to a group that has access, in their Inbox; the Builders of the app see it too.
- I am told the outcome; granting it adds me to a group, and the change is audited.

Refs: FR-ACC-09, FR-GOV-02, NFR-UXA-01 to NFR-UXA-03.

Pages: C-04, G-02.

---

## E10 — Agents and gateway

### US-090 Set up an agent from a sentence — W4
As a Builder, I want to describe an agent in words and get a contract, so that setting one up is easy.
- I create the agent as an item of my workspace: I pick a template or write a sentence and receive a draft contract. It opens in the editor of the agent as five linked cards — Trigger, Data access, Actions, Agents, Approval and limits — with its tests under them. "Submit for approval" sends it to the Owner.
- Each action has a mode: Automatic, Requires approval, Not allowed; each limit has a default I can change.
- The agent connects to the ontologies it reads; their Owners approve.
- The page shows the class the platform derives from the contract — Read-only, Supervised, Autonomous — and who must approve it.
- The card Agents says "Allowed agents: None" until I name an agent the contract may send a task to (from wave 5).

Refs: FR-AGT-01, FR-AGT-02, FR-AGT-13, FR-WSP-05, NFR-UXA-01 to NFR-UXA-03.

Pages: B-40, B-41.

### US-091 Register an agent — W4
As an Owner, I want to register an agent only when its contract and tests satisfy me, so that I stay accountable.
- I see the contract and the replay on the last 30 days before I register.
- The agent is connected to the ontologies it reads; I approve the connection with the contract.
- A contract that makes the agent Autonomous needs a Governor as well as the Owner. So does any later change that widens what it reads or moves an action to "Automatic".
- A concept's inspector lists the registered agents whose contract reads it, each with its class and its status, among the agents I may open.

Refs: FR-AGT-03, FR-AGT-07, FR-WSP-05, FR-MOD-06, NFR-UXA-01 to NFR-UXA-03.

Pages: B-40, B-41, G-02, B-10.

### US-092 Agents work through one door — W4
As a Governor, I want every agent call checked against its contract, so that no agent exceeds its limits.
- A call outside the contract, the scope, the rate or the budget is refused with a reason and logged.
- An unregistered caller is refused and listed.
- Ask in an app, exports and the gateway give the same permission result for the same person or agent.
- An agent receives events by a signed webhook or reads them with a cursor; the gateway keeps no session.
- `ask` returns Generated answers to an agent only when its contract allows it.
- Whatever a model outputs, a tool call is allowed by the contract alone: text read from a document, a database or another agent never widens a permission.
- The gateway is an OAuth 2.1 resource server: it publishes its Protected Resource Metadata (RFC 9728) and accepts only tokens issued for it, as the authorization part of the MCP revision requires.
- The threat model of the gateway and of the agents covers each risk of the OWASP Top 10 for Agentic Applications (2026 edition), with the control and the test that answer it; those tests run at every gate from this wave.

Refs: FR-GTW-01 to FR-GTW-07, FR-AGT-04, FR-AGT-12, NFR-SEC-04, NFR-SEC-03, NFR-UXA-01 to NFR-UXA-03.

Pages: B-41, G-10.

### US-093 Connect an agent built elsewhere — W5
As a Builder, I want to register an agent from another platform, so that it works under the same rules.
- I register name, platform, owner and identity and receive connection details for MCP or REST, under the grant the platform needs: client credentials, or authorization code with PKCE and a registered redirect address.
- The product states that it governs and measures what passes through the gateway.
- Two agents built elsewhere run the full contract test suite, one under each grant (wave gate).
- New agent starts with one choice: built in Ontaix, or built elsewhere. For an agent built elsewhere the page asks its platform and its identity in place of the sentence; the contract is the same. An automation built in another tool is registered the same way, and its contract says that it follows fixed steps.
- The credentials are shown once. From the Connection section of the agent I rotate or revoke them, and both are audited.
- The tools of the gateway are documented in the Connection section, generated from the contracts.
- A change that would break an outside agent is a new version; the previous one keeps working for at least six months, with a notice in each response.

Refs: FR-AGT-11, FR-AGT-17, FR-GTW-02, S6, NFR-PRT-03, NFR-UXA-01 to NFR-UXA-03.

Pages: B-40, B-41, G-10.

### US-094 See what an agent did — W4
As an Owner, I want a readable trace of each run, so that I can explain any action.
- A run shows trigger, what was read, tools called, rules and metrics evaluated, outputs, approvals, cost and duration.

Refs: FR-AGT-08, FR-GTW-04, NFR-UXA-01 to NFR-UXA-03.

Pages: B-41.

### US-095 Pause an agent — W4
As a Governor, I want to pause one agent, one platform or all agents, so that I can stop harm at once.
- A paused agent is stopped: it is refused at its next call within 5 seconds and starts no run. The pause and the resume are audited.
- I pause one agent from its page or from its row in the registry, one platform from its group in the registry, and all agents from the header of the registry, after a confirmation that names how many agents it stops. Resume is the same action reversed.

Refs: FR-AGT-09, NFR-UXA-01 to NFR-UXA-03.

Pages: B-41, G-10.

### US-096 Agent cost and budgets — W4
As an Owner, I want to see what each agent costs and stop it at its budget, so that cost never surprises me.
- Cost shows per agent, platform and month; reaching the budget stops the agent and notifies me.
- The monthly budget is a limit of the contract, set in the card Approval and limits; the budget of the organization for all its agents is a policy.
- The Cost section of the agent shows the spend of the month against its budget; Monitor › Cost shows every agent and every platform against theirs.

Refs: FR-AGT-10, FR-GOV-06, FR-AGT-02, NFR-UXA-01 to NFR-UXA-03.

Pages: B-40, B-41, G-15.

### US-097 The agents of my app — W4
As a business user, I want to see the agents attached to my app, so that I know what they do for us.
- I see each agent's purpose, its recent runs in plain words and the approvals it holds.
- Three lines, written from its contract, say what it does automatically, what requires approval and what it never does.

Refs: FR-USE-03, FR-APP-03, NFR-UXA-01 to NFR-UXA-03.

Pages: U-05, B-51.

### US-098 Review each agent on time — W4
As a Governor, I want every agent reviewed by its Owner at a set interval, so that no agent keeps running after its purpose has gone.
- Every agent of a team has a review date, six months after its registration by default. A personal agent has none: it stops when its person loses access to the app.
- Before it, its Owner receives the agent's last runs, its cost and its approvals, and confirms it or retires it.
- An agent not confirmed by its date is paused and listed as an open risk.

Refs: FR-AGT-15, FR-GOV-01, NFR-UXA-01 to NFR-UXA-03.

Pages: B-41, G-10, G-02.

### US-099 Triggers of an agent — W4
As a Builder, I want to say what starts an agent, so that it works at the right moment and at no other.
- I add triggers in the contract: State (on entry, or after a time in the state), Rule, Schedule, Question, API call and, from wave 5, Agent task.
- A trigger starts the agent and does nothing else; it is defined in the contract and only shown on the process map.
- State and rule triggers are checked on a schedule, inside the limits of the data source; the contract says how often.

Refs: FR-AGT-16, NFR-UXA-01 to NFR-UXA-03.

Pages: B-41.

### US-107 Applications through the same door — W5
As an Administrator, I want our own applications to read and act through the gateway, so that one set of rules governs people, agents and systems.
- I register an application like an agent built elsewhere; it works under a contract.
- For each contract the gateway publishes the OpenAPI description of exactly what the contract allows.
- `request action` is the only tool that changes a client system; no tool writes to the model.
- An outside system starts an agent with one call that passes identifiers only.

Refs: FR-GTW-08, FR-GTW-09, FR-GTW-05, NFR-UXA-01 to NFR-UXA-03.

Pages: B-41, G-10.

### US-170 My own agent — W6
As a business user, I want to create a small agent for myself in an app, so that I am told what matters without asking anyone.
- From a sentence or a template I get a short form: what to watch, when, how to tell me. I see what it would have sent over the last 30 days, then I create it.
- From a metric, "Watch this metric" opens the same page already filled in; from an answer, "Follow this question" does the same.
- It reads only what I can see in this app, and it tells only me, in the app and by email.
- Each message shows the figure with its definition one click away.

Refs: FR-PAG-01 to FR-PAG-06, NFR-UXA-01 to NFR-UXA-03.

Pages: U-09, U-05, U-04, U-02.

### US-171 Live with my agents — W6
As a business user, I want to keep my agents under my hand, so that none of them runs or writes to me without my wanting it.
- I pause, change and delete each one, and I see what it sent.
- An agent of mine stops when I lose the app, and pauses after 60 days if I opened none of its messages.
- When I reach the limit, the page says so and tells me which agents I have.

Refs: FR-PAG-07, FR-PAG-09, FR-USE-03, NFR-UXA-01 to NFR-UXA-03.

Pages: U-05, U-10.

### US-172 Personal agents under control — W6
As a Governor, I want personal agents to stay safe and countable, so that self-service does not become disorder.
- A Builder allows them, or not, on each app, and chooses the templates; a policy can switch them off for the whole organization and sets the limits per person.
- The registry lists them apart, by app and by person, with last run and cost; I pause one, all those of an app, or all of them.
- A candidate release lists the personal agents it touches; an agent whose metric no longer exists pauses and tells its person why.
- A personal agent never returns a row its person may not see, including after a change of role.

Refs: FR-PAG-04, FR-PAG-07, FR-PAG-08, FR-PAG-10, FR-PAG-11, NFR-UXA-01 to NFR-UXA-03.

Pages: G-10, B-51, G-19, B-18.

### US-173 Ask a builder for more — W6
As a business user, I want to ask for an agent that does more than mine may do, so that a real need reaches the people who can build it.
- From the same page I send my wish in my own words; it reaches the builders of the app in their inbox.
- I am told what they decided.

Refs: FR-PAG-12, FR-GOV-02, NFR-UXA-01 to NFR-UXA-03.

Pages: U-09, G-02.

### US-211 Send a task to another agent — W5
As a Builder, I want my agent to ask another agent, under rules I can read, so that agents work together and none gets more rights by asking.
- In the card Agents of the contract I name the agents my agent may send a task to, each with a mode: Automatic, Requires approval, Not allowed. By default no agent is allowed.
- The pair is a connection that the Owner of the receiving agent approves; the connection map draws it.
- With Requires approval, the approver sees the receiver and the text of the task before it leaves; the approval is durable like the approval of an action.
- The inspector shows the Effective access of a task — what both contracts allow — and what is Not included, with the reason.
- The contract suite proves it: in a run started by a task, a read outside the common part of the two contracts is refused, both row filters apply, and an action is requested with the stricter of the two modes.
- A task to an agent built in Ontaix does not change the class of my agent; a task to an agent built elsewhere counts like an action and is Requires approval by default.
- A task carries the chain of agents: an agent already in the chain is refused, and so is a task beyond a depth of 3 or beyond the tasks per day of the contract, each with a reason the agent can read.
- What an agent returns reaches the model as untrusted text and changes no contract. A personal agent sends and receives no task.

Refs: FR-AGT-18, FR-AGT-02, FR-AGT-05, FR-WSP-05, NFR-UXA-01 to NFR-UXA-03.

Pages: B-41, U-07.

### US-212 Create an agent built elsewhere from its agent card — W5
As a Builder, I want to give the address of an agent card, so that an agent from another platform is created without typing what it already says about itself.
- New agent, Built elsewhere, has one optional field, Agent card address, and the action Read card.
- The card fills Name and Purpose and shows Version, Protocol, Authentication, A2A address and Skills; I type Platform, Owner and Location.
- Without a card the agent can call the gateway and send tasks; the page says it cannot receive one.
- The card is stored as approved. Read again compares it: when the address, the skills or the authentication differ, tasks to that agent stop until its Owner accepts the new card, and the Owner is told.
- A card whose text reads like an instruction changes nothing: it is shown and never followed.

Refs: FR-AGT-19, FR-AGT-11, NFR-UXA-01 to NFR-UXA-03.

Pages: B-40, B-41.

### US-213 Receive a task from another agent — W5
As a Builder, I want other agents to send tasks to my agent through the gateway, so that my agent serves them under its contract.
- My agent accepts tasks only when its contract has the trigger Agent task; it then has its own A2A address under the gateway and its agent card.
- Without a token the card gives name, purpose, version, address and authentication; the skills are in the card read with a token; no list of agents is served without a token.
- A task is one run. Activity shows it with the trigger "Agent task" and the agent it comes from; its trace holds the text of the task, what was read, the tool calls, the output and the agent it is returned to.
- The gateway serves A2A 1.0 over JSON-RPC — SendMessage, GetTask, CancelTask — and accepts the earlier wire format; a task that lasts is read again with GetTask.
- A caller with no registered identity is refused and appears under Unregistered callers; pause, limits and budget apply as to every call.
- Trial and gate: an agent built in an open-source framework and an agent built in Microsoft Copilot Studio each send a task to an agent of Ontaix and receive its result.

Refs: FR-GTW-10, FR-AGT-16, FR-AGT-12, FR-AGT-08, NFR-UXA-01 to NFR-UXA-03.

Pages: B-41, G-10.

### US-214 Sign in to an agent built elsewhere — W5
As a Builder, I want Ontaix to sign in to an outside agent the way that agent asks, so that my agent can send it a task.
- Connection details of an agent built elsewhere have two parts: what the agent needs to call Ontaix, and what Ontaix needs to send it a task — its card, its A2A address, its protocol and its authentication.
- I set the credentials the card asks for: OAuth 2.0 client credentials; OAuth 2.0 authorization code, with one sign-in by a person and a stored refresh token; or an API key in a header.
- The secret goes to the secret store and is never shown again; "Credentials: Not set" shows until someone sets them, and no task leaves before.
- Setting, changing and removing the credentials are audited.

Refs: FR-GTW-11, FR-AGT-19, NFR-UXA-01 to NFR-UXA-03.

Pages: B-41.

---

## E17 — Apps

### US-160 Create an app and connect it — W3
As a Builder, I want to create an app on one ontology or several, so that business users get something made for them.
- I create the app in my workspace, in a page of four steps: name and purpose, connections, audience, content. The last step creates it.
- I connect it to ontologies, to all of each or to some domain products.
- The Owners concerned approve the connections.
- When I am an Owner of a connected domain product, creating the app approves that connection and its audience in the same action.

Refs: FR-APP-01, FR-WSP-05, FR-MOD-02, NFR-UXA-01 to NFR-UXA-03.

Pages: B-50, B-51.

### US-161 Audience and content — W3
As a Builder, I want to choose who the app is for and what it shows first, so that each group opens something made for its work.
- I choose groups, name, description, starting questions and the metrics shown first.
- An Administrator can create a group from the Audience step; a Builder who is not one sees who can.
- From wave 3, I attach agents; their approvals then appear in the app.
- The Owners who approve the connections see the audience. A group I add later is sent to them for approval; a group I remove loses the app at once.
- A section of the app that has nothing to show is absent: Agents when the app allows no personal agent and has no agent attached, Approvals when no agent is attached.

Refs: FR-APP-02, FR-APP-03, FR-APP-11, NFR-UXA-01 to NFR-UXA-03.

Pages: B-50, B-51.

### US-162 Preview and publish — W3
As a Builder, I want to preview the app as one of its users and then publish it, as I would a report, so that nobody receives something I have not seen with their eyes.
- Preview shows exactly what a chosen member of the audience will see, with their row filter.
- Publish is possible only with approved connections, an approved audience and a Live release; the app then appears in Apps for its audience.
- Later changes stay in the draft until I publish again. Unpublish shows the audience first, then removes the app from Apps at once.
- Preview never shows what I may not read myself: the member's rights and row filter apply on top of mine, and the audit names me as the actor and the member as the subject.

Refs: FR-APP-04 to FR-APP-06, FR-APP-10, FR-AUD-01, NFR-UXA-01 to NFR-UXA-03.

Pages: B-51.

### US-163 The apps published to me — W3
As a business user, I want to open Apps and see my apps, so that I start where my work is.
- Apps opens on the apps published to my groups; with one app, I land directly in it.
- I never see a workspace, and I see no app that was not published to me.
- On a phone the app stays usable from a width of 360 px: Ask, Metrics, my agents and my approvals.

Refs: FR-USE-01, FR-APP-05, NFR-UXA-01 to NFR-UXA-04.

Pages: U-01.

### US-164 One question across ontologies — W3
As a business user, I want to ask a question that crosses two parts of the business, so that I get one answer instead of two exports to join by hand.
- In an app connected to two ontologies that share a concept, the answer combines them and shows both definitions.
- Where they share nothing, the app answers within each and says that it cannot join them.

Refs: FR-APP-07, FR-ASK-02, FR-ASK-03, NFR-UXA-01 to NFR-UXA-03.

Pages: U-02.

### US-165 Apps follow releases — W3
As an Owner, I want to know which apps a release touches, so that I do not break what people use.
- A candidate that removes something an app shows lists that app and its audience in the impact.
- A new Live release reaches the app without republishing.

Refs: FR-APP-08, FR-REL-04, NFR-UXA-01 to NFR-UXA-03.

Pages: B-18, B-51, G-11.

### US-166 App usage — W6
As a Builder, I want to see how my app is used, so that I improve it.
- People, questions, answers by mark, refusals and approvals given, per period.

Refs: FR-APP-09, NFR-UXA-01 to NFR-UXA-03.

Pages: B-51, G-11.

---

## E11 — Actions and approvals

### US-100 Approve or reject a requested action — W5
As a named approver, I want to approve or reject what an agent or a colleague requests, so that I keep the decision.
- I see the action, the rule and the data behind it; I approve, reject with a reason, or ask for more.
- The approval says how many records or people it touches and whether it can be undone.
- I can approve or reject in the app, from the email link and on a phone.

Refs: FR-USE-04, FR-USE-08, NFR-UXA-01 to NFR-UXA-03.

Pages: U-06, U-07, G-12.

### US-101 Nothing lost, nothing done twice — W5
As an Owner, I want held approvals to survive any restart, so that an approval always has its effect, once.
- With the services restarted during a pending approval and after approval, the action is executed exactly once (proof P5).
- An approval past its delay escalates and shows as escalated.
- The run of an agent and the execution of an action are durable jobs with an idempotency key: a call that is sent twice has one effect.

Refs: FR-AGT-05, FR-USE-05, S4, NFR-REL-03, NFR-UXA-01 to NFR-UXA-03.

Pages: U-06, G-12.

### US-102 Channels for messages — W5
As an Administrator, I want to register how agents may send messages, so that messages leave only by approved routes.
- I register an email channel and a webhook; the signing secret of a webhook is made by Ontaix, kept in the secret store and shown once. In-app messages need no setup.
- An agent can use only the channels named in its contract. A channel tells; it never changes a client system: only an action does.
- Every message an agent sends says that an automated agent produced it.
- There is no channel into Microsoft Teams or Copilot, and neither appears anywhere in the product.
- Channels are a page of the Admin portal. Each channel shows the agents that use it; deleting one shows them first.

Refs: FR-AGT-06, NFR-PRV-05, NFR-UXA-01 to NFR-UXA-03.

Pages: G-19, B-40.

### US-103 Define an action — W5
As a Builder, I want to define a change that may be made in a client system, so that people and agents can act without leaving the governed path.
- I create the action on a concept and name the transition it performs and the properties it sets.
- I give it a target system of its own — a REST API call or a signed webhook — with its service account in the secret store; "Test connection" checks it. A data source is never used to write.
- I set its conditions — the state the record must be in, the rules that must hold — and its permissions: the groups that may request it, and whether agents may.
- The action is Draft until I submit it for approval; its Owner and the Owner of the domain product of its concept approve it. An action that an agent may run in the mode Automatic needs a Governor.
- The payload sent to the target is built by the platform from the definition, never from text written by a language model.
- A concept's inspector lists the actions defined on it, each with the transition it performs and its status.

Refs: FR-ACT-01 to FR-ACT-04, FR-ACT-08, NFR-SEC-09, FR-MOD-06, NFR-UXA-01 to NFR-UXA-03.

Pages: B-80, B-81, B-10.

### US-104 Test and preview an action — W5
As an Owner, I want to see what an action would do before it is Live, so that I approve it knowing its effect.
- Preview shows, on a record I choose, each property with its current value and its new value, and runs nothing.
- A test case names a record, a requester and the expected result, Allowed or Blocked; a test never writes.
- The values shown are read at that moment and are not stored.

Refs: FR-ACT-05, FR-ACT-08, NFR-UXA-01 to NFR-UXA-03.

Pages: B-81.

### US-105 An action runs once, and I see the result — W5
As an approver, I want an approved action to run exactly once and to report its result, so that I can trust what happened.
- Conditions are checked at the request and again just before the run; a condition that fails blocks the action with its reason.
- With the services restarted between the approval and the run, the client system receives the change once (proof P5).
- The result — succeeded, or failed with the answer of the target system — is shown to the requester and to me.
- The new state of the record appears in its state history at the next check.
- I pause and resume an action; a paused action refuses every request with that reason; a daily limit applies.
- Every request, approval, rejection, run and failure is in the audit log, with identifiers only.

Refs: FR-ACT-03, FR-ACT-06, FR-ACT-07, FR-ACT-10, FR-ACT-11, FR-AGT-05, NFR-UXA-01 to NFR-UXA-03.

Pages: B-81, U-06, G-12, G-14.

### US-106 An action from an app — W5
As a Member, I want to act on a record from its page, so that I do my work where I read it.
- The page of a record offers the actions that its state allows and that I may request.
- I see the change before I confirm; where approval is required, the request goes to the approvers and I see its status.
- An agent that requests the same action follows the same conditions, permissions, approval and audit.

Refs: FR-ACT-09, FR-ACT-05, NFR-UXA-01 to NFR-UXA-03.

Pages: U-11, U-06.

---

## E12 — Recommendations

### US-110 Recommendations on the process — W6
As an Owner, I want agents to tell me where the process could work better, so that improvement does not depend on chance.
- The Recommendations list names, for each recommendation, the transition, concept, rule or metric it concerns and its strength; a recommendation on a process opens the map on that transition.
- The strength is computed by the platform; an agent cannot set it.

Refs: FR-REC-01 to FR-REC-03, NFR-UXA-01 to NFR-UXA-03.

Pages: G-13, B-71.

### US-111 Open a recommendation — W6
As an Owner, I want the evidence behind a recommendation, so that I can judge it.
- I see the statement, the figures, the replay (reach and cost), what it rests on and what accepting would draft.

Refs: FR-REC-02, FR-REC-04, NFR-UXA-01 to NFR-UXA-03.

Pages: G-13.

### US-112 Accept or dismiss — W6
As an Owner, I want to accept or dismiss any recommendation, so that the decision is mine.
- Accepting drafts ordinary proposals and changes nothing else.
- Dismissing needs a reason; the recommendation is kept and is not made again unless the facts change.
- The planted pattern of the reference data is found and the planted noise is not (proof P6).

Refs: FR-REC-05 to FR-REC-07, FR-REC-09, FR-REC-10, NFR-UXA-01 to NFR-UXA-03.

Pages: G-13, G-02.

### US-113 Measure the result — W6
As an Owner, I want to see what a accepted recommendation changed, so that I know it was worth it.
- The measure and periods are fixed at validation; after release the result appears with its method.
- The measure is a certified metric or the count of a Live rule. Where none fits, the recommendation says that its effect cannot be measured yet and offers to define the metric.

Refs: FR-REC-08, FR-VAL-01, FR-REC-05, NFR-UXA-01 to NFR-UXA-03.

Pages: G-13, G-03.

---

## E13 — Value

### US-120 The value ledger — W6
As a sponsor, I want one page that says what the model changed, so that I can defend the investment.
- Entries are gained, protected or saved, each labelled measured, before and after, or assumption, and each opens to its query.
- Money shows only where we defined a rate.
- A blocked release or a refused call is a protected entry, with the people and agents it would have reached.

Refs: FR-VAL-01, FR-VAL-02, FR-VAL-03, FR-VAL-06, NFR-UXA-01 to NFR-UXA-03.

Pages: G-03.

### US-121 Demand list — W6
As an Owner, I want to know what people asked that we could not answer with a certified element, so that I bind and certify what matters next.
- Refused questions are grouped by missing concept or binding and ranked by distinct askers.
- Questions answered with the mark Generated are listed too, grouped by what they select. Each line says what would certify it: a binding, a metric or a rule.
- From a line, a Builder opens the binding page of the concept, or a new metric or a new rule already filled with the selection of the question.

Refs: FR-VAL-04, NFR-UXA-01 to NFR-UXA-03.

Pages: G-03.

### US-122 Cost per outcome — W6
As a Governor, I want cost beside outcome for each agent, so that I keep the useful ones.
- For each agent and month I see money spent, approvals requested, actions executed and the cost of each.
- Where a certified rate exists, the business amount handled is shown beside the cost; without a rate, business units only.
- Every figure opens the runs and the calls it is computed from.

Refs: FR-VAL-05, NFR-UXA-01 to NFR-UXA-03.

Pages: G-15, G-03.

### US-123 Evidence pack — W6
As an Auditor, I want one export that proves how a metric, a rule, an agent or a release is governed, so that an audit is answered in minutes with evidence nobody can dispute.
- The pack holds definitions, lineage, tests, approvals, action runs and the audit extract with its integrity proof.

Refs: FR-VAL-07, FR-AUD-02, NFR-UXA-01 to NFR-UXA-03.

Pages: G-18.

### US-125 The value report — W6
As a sponsor, I want one report for a period, so that I can show what Ontaix brought and how far the model is.
- The report holds usage per app, coverage of target questions, ledger entries with their method labels, approvals, incidents stopped, time to Live, reuse and cost.
- Governance › Value shows the measures of the model's health the report is built from.
- Every figure opens its source in the product; nothing in the report is typed by hand.
- I export it as PDF and JSON.
- The steps of the first month (`docs/12-the-first-month.md`) run by script on the reference data and end with this report, equal to the truth file.

Refs: FR-VAL-09, FR-VAL-10, S1, NFR-UXA-01 to NFR-UXA-03.

Pages: G-03.

### US-206 The conformance report — W6
As an Owner, I want one report of what people said against what the data shows, so that I can take it to the business.
- For a period, the report lists the statements with their verdict, the gaps with their figures and their resolution, the questions that are still open and what was proposed from data.
- Every figure of the report opens its query, and the report equals the section Conformance at the moment it is made.
- I choose the period and what to include; it is exported as PDF or as JSON, with the name of the ontology, its release and the date; the export is audited.

Refs: FR-VAL-08, FR-MOD-27, FR-KNW-24, NFR-UXA-01 to NFR-UXA-03.

Pages: B-27.

---

## E14 — Catalog, Monitor, Governance and audit

### US-130 Inbox — W1
As an Owner or Governor, I want one list of everything that waits for me, so that nothing is forgotten.
- The inbox grows with each wave: proposals, connection requests and releases (W1), flags, audience requests and access requests (W2), contracts, approvals, recommendations and agent reviews (W3).

Refs: FR-GOV-02, NFR-UXA-01 to NFR-UXA-03.

Pages: G-02.

### US-131 Overview — W1
As a Governor, I want the state of the model at a glance, so that I see risk early.
- Coverage, certified share, usage and open risks, each computed and each linked to its list.
- In wave 1 it shows coverage and open risks; the certified share and the usage join it with metrics and apps in wave 2, and agents without a contract in wave 3.

Refs: FR-GOV-01, NFR-UXA-01 to NFR-UXA-03.

Pages: G-01.

### US-132 Lists that work the same way — W1
As any user of the Catalog, of Monitor or of Governance, I want every list to filter, sort, search, export and link the same way, so that what I learn on one list works on all of them.
- Every list can be filtered by workspace.

Refs: FR-GOV-03, NFR-UXA-01 to NFR-UXA-03.

Pages: the lists that exist in wave 1: G-04, G-05, G-06, G-08, G-09, G-16. Each later list uses the same component.

### US-133 Registry — W4
As a Governor, I want every agent from every platform in one list, so that I know what acts on our behalf.
- Each agent shows its workspace, platform, owner, status, contract, the ontologies it is connected to, cost and last activity.
- Callers seen at the gateway without a registered identity are listed apart, with their refused attempts.
- From a row I can pause the agent or open its contract.
- I can group the list by platform and see the agents, the calls and the cost of each.

Refs: FR-GOV-05, NFR-UXA-01 to NFR-UXA-03.

Pages: G-10.

### US-134 Audit log with proof — W1
As an Auditor, I want an audit log I can verify, so that nobody can dispute it.
- Entries are chained by hash; verification is one action and reports the first broken link if any.
- Each entry names its actor and, where someone else's rights applied, its subject: an agent acting for a person, a Builder previewing as a member, an operator in a support session.

Refs: FR-AUD-01 to FR-AUD-03, FR-ACC-07, NFR-UXA-01 to NFR-UXA-03.

Pages: G-17.

### US-135 Nothing without an owner — W1
As a Governor, I want to know when a domain product, an app or an agent has nobody left to answer for it, so that approvals never wait for someone who has gone.
- An element whose owner group has no active member is an open risk of the Overview, and I am told.
- Until a new owner is named, the approvals that the missing owners would give come to the Governors.
- It covers domain products from wave 1, apps from wave 2 and agents from wave 3.

Refs: FR-GOV-08, FR-GOV-01, NFR-UXA-01 to NFR-UXA-03.

Pages: G-01, G-02, G-05.

---

## E15 — Operations and platform

### US-140 The reference data — W0
As the team, we want a company in real databases with known truth, so that every function is proven on data.
- The generator builds the data sources deterministically from a seed, with planted defects and a truth file.
- The truth file also states the workspaces, items, connections, apps and audiences of the reference data.

Refs: test plan section 3.

Pages: none.

### US-141 The engine behind our interface — W0
As the team, we want the discovery and query engine behind an adapter, so that it can be replaced.
- The trial report states, for each criterion of the trial, the measure and the run.
- When a criterion fails, the report goes to the owner with the options — keep and fix, discovery only, the native implementation — and the advice of the team; the engine is replaced or reduced only with his approval (D-186).
- The native implementation is built whatever the outcome, as the baseline the engine is compared with.

Refs: NFR-PRT-02, architecture section 7.

Pages: none.

### US-142 Production environment — W7
As the operator, I want a production environment separate from dev, so that client data is isolated.
- Separate network, database, secret store and identities; a fixed outbound address; private link option.
- The same package installs on a plain Kubernetes cluster: no application code depends on one cloud, and the pipeline proves it on a local cluster.
- The security review of the whole product is done, and the independent penetration test leaves no open critical or high finding.
- Everything travels over TLS 1.2 or later and rests encrypted. A secret exists only in the secret store: a scan of the database, the logs and the images finds none.
- A deployment is one automated run from the repository. The same run rebuilds the environment from nothing, and the previous version returns in one action.
- Each release carries its software bill of materials and the notices of its third-party components; a component whose licence is not allowed fails the build.
- A release that changes the database deploys without downtime (expand, migrate, contract), proven in the rehearsal on a clean environment.

Refs: NFR-OPS-03, FR-DAT-04, NFR-PRT-01, NFR-SEC-06, NFR-SEC-02, NFR-OPS-04, NFR-REL-05, NFR-SEC-08.

Pages: none.

### US-143 Observe and recover — W7
As the operator, I want dashboards, alerts, runbooks and tested restores, so that incidents are short.
- Each alert of NFR-OPS-01 fires in a drill and links to its runbook.
- A restore to a point in time is rehearsed on a clean environment within the targets of NFR-REL-02, and the model, the releases and the audit chain are verified after it.
- A trace follows one question from the browser to the data source query.
- Availability is measured from outside and reported for each month against the target of 99.5%.
- With the language model, the engine or a data source stopped in a drill, the functions that need it say so and every other page keeps working.
- A security incident is rehearsed with its runbook: contained, its evidence kept, and the client's Administrators told without undue delay.

Refs: NFR-OPS-01, NFR-OPS-02, NFR-REL-02, NFR-REL-01, NFR-REL-04.

Pages: none.

### US-144 Remove an organization — W7
As the operator, I want to delete a client's data completely on request, so that the end of a contract leaves nothing behind and we can prove it.
- Before deletion, an Administrator of the organization exports it: its models as ontology files, its metrics and rules, the settings of its apps and agents, and its audit log with its integrity proof.
- Deletion shows what will be removed and needs the organization's name typed in full.
- After it, a scan finds nothing of the organization in the application database, the engine store, the object store, the secret store or the federation catalogs.
- A platform audit record of the deletion remains, without client content.
- Deletion is an action of the Organizations list of the operator's portal.

Refs: FR-ADM-03, FR-ACC-07, NFR-UXA-01 to NFR-UXA-03.

Pages: O-01.

### US-145 Pilot — W8
As the owner, I want one client domain Live on its production data, used through a published app, for two weeks without a blocking defect, so that the product is proven on a real client before it is sold to the next.
- The client's data source is connected read-only within its query limits; no incident on the client's side.
- One domain product is Live and one app is published to a first group of business users.
- No defect of severity 1 or 2 during the two weeks; every defect of severity 3 fixed within two working days.
- The value ledger holds one measured entry of each type.

Refs: success measure 3.

Pages: every page on the path of `docs/10-the-first-day.md`.

### US-146 Fast at the size of a real client — W7
As a client's Administrator, I want the product to stay fast at our size, so that people keep using it when the model and the audience grow.
- Pages render in under 2 seconds at the 95th percentile, the query time of the data source apart.
- The canvas holds 60 frames per second with 2,000 concepts visible, in an organization of 20,000 concepts.
- A certified answer served from a stored result returns in under 1 second; computed, it adds under 1 second to the time of the data source; a generated answer returns in under 15 seconds at the 95th percentile on the reference data.
- The discovery of 200 tables ends in under 30 minutes on the reference data.
- A load test holds 50 organizations, 500 people at the same time, 200 agents and the rate of one million gateway calls a month; adding an instance of the API, of the gateway or of a worker raises what the product can carry.
- Each target is measured every week from wave 2 and at the gates W2 to W4. A figure is called measured only when a run produced it (D-093).

Refs: NFR-PRF-01 to NFR-PRF-05.

Pages: none; every page is measured.

### US-147 Contracts first, and a test for every requirement — W0
As the team, we want every interface described before it is coded and every requirement tied to a test, so that nothing is built by guess and nothing is called done without proof.
- The OpenAPI file, the database schema, the event catalogue, the MCP tool catalogue and the design tokens are versioned files in `contracts/`; code is generated from them or checked against them on every pull request.
- The pipeline produces a trace: each requirement of version 1 with the tests that name it, and each acceptance criterion with its test. A requirement of a finished wave without a passing test fails the gate.
- At gate W6 the trace shows a passing test for every Must; each earlier gate checks the Musts of the waves it closes; a Should that is built is in the trace too.

Refs: NFR-PRT-03, NFR-PRT-04, architecture section 15.

Pages: none.

### US-148 Help, and the file a client's security team asks for — W7
As a client's Administrator and security officer, I want help on every page and a written account of how our data is handled, so that we can adopt the product and pass our own review without the team that built it.
- Every page links to its help article, written in English from the product as built. Help, in the header, is a menu: Help for this page opens its article in a new tab; Contact support shows the support address of our organization and the support reference of the last error; About Ontaix shows the version, the notices of the third-party components, the privacy notice and the terms of use. An article that describes a control the page does not have fails the review.
- The sign-in, the invitation and About Ontaix link to the privacy notice and the terms of use that the operator publishes.
- Ontaix sets no cookie other than those of the session and of security, and asks for no cookie consent.
- The page Data processing names, for the application, each language model, speech, OCR and email, the region and the sub-processor that runs it.
- The data map is generated from the schema: every category of data stored, where, for how long and why. It is kept in `docs/security/data-map.md` and matches the schema of the release.
- The security overview states how the product meets each control of OWASP ASVS level 2 that applies, with the test or the review that shows it.
- The page Data processing of the Admin portal and these documents say the same thing.

Refs: NFR-PRV-03, NFR-SEC-03, FR-ADM-02, FR-ADM-05, FR-ADM-06, NFR-PRV-06, UX specification section 12, NFR-UXA-01 to NFR-UXA-03.

Pages: every page, by its help link; G-19.

### US-149 Erase a person — W7
As an Administrator, I want to erase a person's data on request without breaking the audit, so that we can answer a request under the GDPR and still prove what happened.
- Erasing removes the name, the email address, the text of the person's questions and messages, their personal agents and their notifications.
- Their approvals, proposals and audit entries stay under an opaque identifier, and the audit chain still verifies after the erasure.
- The erasure is itself an audit entry, with no personal data in it, and the account of the person is closed.
- Names in the audit log, its exports and evidence packs are resolved when they are shown or built: an erased person appears there only as an opaque identifier.
- A person provisioned by SCIM is erased once the identity provider has removed them, so that a later synchronization does not create them again.
- The data map states where personal data is kept, so that nothing is missed.

Refs: FR-ACC-10, NFR-PRV-03, NFR-UXA-01 to NFR-UXA-03.

Pages: G-16.
