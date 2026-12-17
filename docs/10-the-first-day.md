# Ontaix V2 — The first day

From the first sign-in in a new, empty organization to a published app; then the same app in the
hands of a business user; then what comes back to the builder. This is the owner's acceptance
scenario. It is also the script of an end-to-end test that runs on every nightly build from wave 3
(test plan, suite "The first day"), a usability run with a person who has never seen the product,
and the order of the screens on the design canvas (page "The first day"), whose pictures are in
`design/screens/` (section 5).

The product starts empty: no organization, no person, no workspace and no item exists before the
steps below, and no company is named anywhere (decision D-153). The script runs on the reference
data of the test plan, which stands for a client's systems: the workspace it creates is
"Operations"; the knowledge is "Purchase-to-pay workshop"; the data source is "ERP" (SQL Server)
and its dataset "ERP purchasing"; the ontology is "Operations", with the domain product "Supply
chain"; the metric is "On-time delivery rate"; the rule is "Late delivery"; the group is
"Buyers"; the app is "Supply chain". The ontology must answer three questions: "What is our
on-time delivery rate?", "Which deliveries are late?" and "Which orders are not confirmed by the
supplier?". The workshop holds one conflict, on the meaning of "Open order"; it waits for a
Governor and blocks nothing else (decision D-081).

On the first day one person can hold three roles: Administrator, Builder and Owner. Each step names
the role that acts, so that the same script runs with three people.

## 1. Before the first sign-in

| Who | What |
|---|---|
| The platform operator | Creates the organization in the operator's portal and invites its first Administrator. The organization starts empty: nothing is seeded. |
| The first Administrator | Has one transcript, one recording or documents of a workshop. |
| The client's IT | Creates a read-only account on the database, and allows the fixed address of Ontaix on its network, or opens a private link. |
| The first Administrator | Knows who the first business users are. |

## 2. The thirty steps

| # | Role | Page | The person | Ontaix |
|---|---|---|---|---|
| 1 | Administrator | C-01, C-02 | Signs in and sets two-step verification. | Requires two-step verification for an Administrator on a local account. |
| 2 | Administrator | H-01, B-01 | Arrives on Home, which shows the first steps to a first app, and opens Workspaces, which is empty. | Shows the first steps on Home (FR-WSP-16); says on Workspaces what a workspace is. |
| 3 | Administrator | B-05, B-02 | Creates the workspace "Operations". | Creates its two groups with the creator in both (FR-WSP-15). The empty workspace offers Data source, Knowledge and Ontology. |
| 4 | Builder | B-20, B-21 | New › Knowledge: a name, its topic, drops the transcript, creates. | Stores the file, reads it as a job against the topic, shows its status; the person may leave and is notified. Opening the file shows it sentence by sentence, each with its result: Used, No fact or Off topic (FR-KNW-17, FR-KNW-23). |
| 5 | Builder | B-22 | Reads the statements beside the transcript. Optional: may discard a statement, correct its wording or ask for a change in the bar; nothing has to be done here. | Shows the material as received and the statements by type, each with sentence, speaker and minute, its parts, a confidence in three bands with its checks, conflicts first; one statement has a question, because nobody said from which state the two working days are counted (FR-KNW-18 to FR-KNW-20). Summary then shows what is prepared for the ontology, the process and the business logic (FR-KNW-21). |
| 6 | Builder | B-09 | New › Ontology: name, what it describes, the first domain product and its owners, the questions it must answer, start from the knowledge. | Creates the ontology and its domain product; approves the connection to the knowledge at once (same workspace); starts generating proposals. |
| 7 | Owner | B-10 | Reviews the proposals in Changes; approves one, a branch, or all. | Shows each proposal with its evidence; puts approved concepts on the canvas; raises two statements that disagree as a conflict that needs a Governor, and keeps the contested element out of the model. |
| 8 | Administrator | B-30, B-33 | New › Data source in three steps: Connection · Scope · Limits. The tables and columns chosen in Scope become the dataset "ERP purchasing". | Sends the password to the secret store; the connection test reports reach, sign-in, schemas, and any write privilege as a warning to acknowledge. |
| 9 | Builder | B-33, B-11, B-12 | Connects the ontology to the dataset, from the page of the dataset or from Ontology › Data, then runs discovery. | Approves the connection at once (same workspace); proposes bindings, each checked on the real data by our own queries, and the states of Purchase order from its status column. |
| 10 | Owner | B-11, B-10 | Approves the bindings and the state list. | Adds them to the draft; the canvas shows which concepts have data behind them, and a concept with states shows how many records are in each. |
| 11 | Builder, Owner | B-16, B-14 | Writes a metric as a sentence; adds one test. The Owner certifies: in the same click when the builder is an owner (D-088). | Drafts the structure; the compiler writes the query; shows the value today and the records excluded. |
| 12 | Builder, Owner | B-15 | Writes a rule as a sentence; adds one case that must match and one that must not. The Owner approves: in the same click when the builder is an owner. | Shows the count today and the records it cannot judge, by missing property. |
| 13 | Builder | B-17 | Runs each target question, checks the answer, saves it as expected; sends to Test. | Shows the coverage of the target questions; freezes the candidate. |
| 14 | Owner | B-18 | Opens the release: changes, checks, impact, approvals. Goes Live. | Runs every check; refuses Live while one fails; names in the notes the conflict left open; moves the Live pointer in one transaction. |
| 15 | Builder | B-02, B-50 | New › App in four steps: Name and purpose · Connections · Audience · Content. | Says where the app is created; lists the Live domain products it can read. |
| 16 | Administrator | B-50 | In the Audience step, creates the group "Buyers" and invites its members. A row filter, if one is needed, is set in the Admin portal. | Sends the invitations; lists the group in Admin portal › Groups; applies a scope to every later read. |
| 17 | Owner | B-50, G-02 | Approves the connection and the audience: with the creation of the app when the builder is an owner, otherwise in the Inbox. | Shows who will read what through the app before the approval; records the approval. |
| 18 | Builder | B-51 | Previews the app as one member of Buyers. | Runs the preview with that person's rights and row filter, through the same path as Apps. |
| 19 | Builder | B-51 | Publishes. | Checks approved connections, approved audience and a Live release; writes an immutable version; the first steps leave the Workspaces page. |
| 20 | Member | C-06, U-02 | Accepts the invitation and signs in. | Opens the only app directly; never shows a workspace, a folder or the word "ontology". |
| 21 | Member | U-02 | Asks "What is our on-time delivery rate this month?" | Answers from the certified metric: value, mark Certified, release, freshness; says that answers are produced by an AI system. |
| 22 | Member | U-02 | Opens "How this was worked out". | Shows what was counted, how in plain words, where the data comes from, what to keep in mind, the query. |
| 23 | Member | U-02 | Asks "Late deliveries by supplier last month". | Compiles a selection; answers with the mark Generated and what to do with it. |
| 24 | Member | U-02 | Asks about penalties, which have no data. | Refuses, says what is missing, offers the next step, records the demand. |
| 25 | Member | U-03, U-04 | Opens Metrics, then one metric. | Shows value, trend, breakdown, definition, lineage, export. |
| 26 | Member | U-02 | Flags an answer as wrong, with a reason. | Sends the flag to the Owner; tells the person the outcome later. |
| 27 | Member | U-08 | Reads what the words mean, in a list; suggests a change. | Shows the Live model read-only; records the suggestion as a proposal. |
| 28 | Member | U-09, U-10 | Creates a personal agent from one sentence. | Drafts the recipe; replays it on the last 30 days; runs it without a language model; tells only this person. |
| 29 | Member | U-02 | Opens the app on a phone. | Offers every action of an app at 360 px. |
| 30 | Owner, Builder | G-02, G-03, B-51 | Opens the Inbox, the demand list and the usage of the app. | Shows the flag and the suggestion; the questions that had no certified answer, each with what would certify it; people, questions and answers by mark. A new release reaches the app without republishing. |

## 3. Targets, measured by the usability runs

| From | To | Target |
|---|---|---|
| An uploaded transcript | A first approved concept | Under 20 minutes |
| A connected data source | A first certified metric | Under 60 minutes |
| New › App | A published app | Under 10 minutes |
| The first sign-in | A published app with one certified metric | Under three hours of work (initial value, assumption A-031) |
| A business user's first sign-in | A first certified answer | Under 2 minutes |
| The Agents section | A first personal agent | Under 3 minutes |

## 4. What the scripted run asserts

- Every page on the path has its first-use state: what it is for, and the one action that starts it.
- No step needs a page that was not named above, and no step needs help from outside the product.
- The second person appears only where the rules ask for one: a conflict, a rename, a change to a
  Live rule or metric (FR-MOD-03, FR-MOD-04). On this day the conflict waits for a Governor and the
  release goes Live without the contested element.
- The business user reaches a certified answer without seeing a workspace, a folder, a binding or a
  query they did not ask to see.
- Every figure shown on the way opens its query (S1); the refusal of step 24 is a typed result (S6).
- From wave 3 the script holds steps 1 to 27, step 29 and the Inbox of step 30. Step 28 and the
  rest of step 30 join it in wave 6, with personal agents, the demand list and the usage of an
  app (decision D-100). What follows the first day is `docs/12-the-first-month.md`.

## 5. The screens

The scenario is drawn screen by screen: fifty screens in nine parts, S01 to S50. The pictures are
in `design/screens/`, one file per screen; the folder holds every window of the product, 183
screens, and the first day is the walk through fifty of them. A step can take several
screens (the three steps of a new data source), and a screen belongs to one step.

| Part | What happens | Screens | Steps |
|---|---|---|---|
| 1 | First sign-in and workspace | S01 to S05 | 1 to 3 |
| 2 | Knowledge | S06 to S08 | 4 and 5 |
| 3 | Ontology | S09 to S11 | 6 and 7 |
| 4 | Data source, dataset and data | S12 to S19 | 8 to 10 |
| 5 | Business logic: a metric and a rule | S20 to S22 | 11 and 12 |
| 6 | Test and release | S23 to S25 | 13 and 14 |
| 7 | The app and its people | S26 to S34 | 15 to 19 |
| 8 | The business user | S35 to S47 | 20 to 29 |
| 9 | What comes back to the builder | S48 to S50 | 30 |

The list of the screens, each with its page and its step, is in `design/screens/README.md`.
The pictures show the product when version 1 is complete: during the waves, a page shows only
what exists then.
