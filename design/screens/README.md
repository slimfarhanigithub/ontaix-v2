# Ontaix V2 — The screens

One picture per screen, 183 screens: every window of the product, in the order of the rail. A
window is a page, a section of an item or of an app, a tab, or a dialog or a menu that the
specification names; some windows have several pictures, one for each state worth showing. The
pictures are the reference for layout and wording; the UX specification wins on behaviour and on
the states a picture does not show (loading, error, no permission). Every picture follows the
wording and format standard of UX specification section 10: a label, a value, a status and an
action, never a sentence that explains the screen.

The screens name no company. Their figures are those of the reference data of the test plan, and a
person field shows the person who did the act — who uploaded, approved, certified, published or
requested — never the person who is signed in. The names stand for whoever holds those roles. The
pictures show the product when version 1 is complete: during the waves, a page shows only what
exists then. A picture adds no feature of its own: what it shows and no requirement describes is
not built from the picture.

The story the screens tell has two moments in one organization: its first two days, 25 and 26
November 2026, for what is built; and 23 December 2026 for what runs and is governed. The first
day (`docs/10-the-first-day.md`) is the walk through S01 to S50, in order. The first month
(`docs/12-the-first-month.md`) walks through the screens marked "First month" and those of the
agents, the actions, Monitor and Governance.

A file is named after its screen. The column Page gives the page of UX specification section 7.
The motion between the model and the process view is in `design/motion/`.

## Account, Home and Inbox

| File | What it shows | Window | Page | Walk |
|---|---|---|---|---|
| `S01-Sign-in.png` | Sign in | Sign-in and account › Sign in | C-01 | First day, step 1 |
| `N82-Forgot-password.png` | Forgot password | Sign-in and account › Forgot password | C-01 | — |
| `S02-Two-step-verification-setup.png` | Two-step verification, setup | Sign-in and account › Two-step verification, setup | C-02 | First day, step 1 |
| `N83-Two-step-verification-code.png` | Two-step verification, code | Sign-in and account › Two-step verification, code | C-02 | — |
| `N84-Choose-organization.png` | Choose organization | Sign-in and account › Choose organization | C-03 | — |
| `S35-Invitation.png` | Invitation | Sign-in and account › Invitation | C-06 | First day, step 20 |
| `N85-No-access.png` | No access | Sign-in and account › No access | C-04 | — |
| `N86-Not-found.png` | Not found | Sign-in and account › Not found | C-04 | — |
| `N87-Error.png` | Error | Sign-in and account › Error | C-04 | — |
| `N88-Profile.png` | Profile | Sign-in and account › Profile | C-05 | — |
| `N89-Account-menu.png` | Account menu | Sign-in and account › Account menu | — | — |
| `N90-Help-menu.png` | Help menu | Sign-in and account › Help menu | — | — |
| `N91-Search.png` | Search | Sign-in and account › Search (command menu) | — | — |
| `N01-Home.png` | Home | Home › Home | H-01 | — |
| `S03-Workspaces-first-steps.png` | Home · First steps | Home › Home, first steps | H-01 | First day, step 2 |
| `S48-Inbox.png` | Inbox | Inbox › Inbox | G-02 | First day, step 30 |

## Workspaces

| File | What it shows | Window | Page | Walk |
|---|---|---|---|---|
| `N05-Workspaces.png` | Workspaces | Workspaces › Workspace › Workspaces | B-01 | — |
| `S04-New-workspace.png` | Home · New workspace | Workspaces › Workspace › New workspace | B-05 | First day, step 3 |
| `S05-Workspace-empty.png` | Workspaces · Workspace, empty | Workspaces › Workspace › Workspace | B-02 | First day, step 3 |
| `S26-New-menu.png` | Workspaces · Workspace, New | Workspaces › Workspace › Workspace | B-02 | First day, step 15 |
| `N06-Folder.png` | Workspaces · Workspace, a folder | Workspaces › Workspace › Folder | B-02 | — |
| `N07-New-folder.png` | Workspaces · New folder | Workspaces › Workspace › New folder | B-03 | — |
| `N08-Move-to.png` | Workspaces · Move to | Workspaces › Workspace › Move to | B-04 | — |
| `N09-Members.png` | Workspaces · Members | Workspaces › Workspace › Members | B-06 | — |
| `N10-Recycle-bin.png` | Workspaces · Recycle bin | Workspaces › Workspace › Recycle bin | B-07 | — |
| `G01-Workspace-Git.png` | Workspaces · Workspace, Git integration | Workspaces › Workspace › Git integration | B-61 | First month, step 27 |
| `N11-Import-definition.png` | Workspaces · Import definition | Workspaces › Workspace › Import definition | B-62 | — |
| `S27-App-name.png` | Workspaces · New app, step 1 of 4 | Workspaces › App › New app | B-50 | First day, step 15 |
| `S28-App-connections.png` | Workspaces · New app, step 2 of 4 | Workspaces › App › New app | B-50 | First day, step 15 |
| `S30-App-audience.png` | Workspaces · New app, step 3 of 4 | Workspaces › App › New app | B-50 | First day, step 16 |
| `S31-App-content.png` | Workspaces · New app, step 4 of 4 | Workspaces › App › New app | B-50 | First day, step 17 |
| `S29-App-new-group.png` | Workspaces · New app, step 3 of 4 | Workspaces › App › New group | B-50 | First day, step 16 |
| `S32-App-draft.png` | Workspaces · App, draft | Workspaces › App › Content | B-51 | First day, step 17 |
| `S34-App-published.png` | Workspaces · App, published | Workspaces › App › Content | B-51 | First day, step 19 |
| `N41-App-audience.png` | Workspaces · App, audience | Workspaces › App › Audience | B-51 | — |
| `S33-App-preview.png` | Workspaces · App, preview | Workspaces › App › Preview | B-51 | First day, step 18 |
| `S50-App-usage.png` | Workspaces · App, usage | Workspaces › App › Usage | B-51 | First day, step 30 |

## Workspaces · Knowledge and ontology

| File | What it shows | Window | Page | Walk |
|---|---|---|---|---|
| `S06-New-knowledge.png` | Workspaces · New knowledge | Workspaces › Knowledge › New knowledge | B-20 | First day, step 4 |
| `S07-Knowledge-material.png` | Workspaces · Knowledge, material | Workspaces › Knowledge › Material | B-21 | First day, step 4 |
| `N125-Knowledge-original.png` | Workspaces · Knowledge, a file and the result of each sentence | Workspaces › Knowledge › Material | B-21 | — |
| `N128-Knowledge-off-topic.png` | Workspaces · Knowledge, the sentences off topic | Workspaces › Knowledge › Material | B-21 | — |
| `S08-Knowledge-statements.png` | Workspaces · Knowledge, statements | Workspaces › Knowledge › Statements | B-22 | First day, step 5 |
| `N126-Knowledge-statement-parts.png` | Workspaces · Knowledge, a statement: its parts and its question | Workspaces › Knowledge › Statements | B-22 | — |
| `N116-Knowledge-statements-checked.png` | Workspaces · Knowledge, statements checked against the data | Workspaces › Knowledge › Statements | B-22 | — |
| `N127-Knowledge-summary.png` | Workspaces · Knowledge, summary: what is prepared for each item | Workspaces › Knowledge › Summary | B-25 | — |
| `S57-Knowledge-versions.png` | Workspaces · Knowledge, versions | Workspaces › Knowledge › Versions | B-24 | First month |
| `N12-Knowledge-connections.png` | Workspaces · Knowledge, connections | Workspaces › Knowledge › Connections | B-23 | — |
| `S09-New-ontology.png` | Workspaces · New ontology | Workspaces › Ontology › New ontology | B-09 | First day, step 6 |
| `N120-New-ontology-from-data.png` | Workspaces · New ontology, from a dataset | Workspaces › Ontology › New ontology | B-09 | — |
| `N13-Ontology-import.png` | Workspaces · Ontology, import | Workspaces › Ontology › Import | B-08 | — |
| `S10-Model-proposals.png` | Workspaces · Ontology, proposals | Workspaces › Ontology › Model | B-10 | First day, step 7 |
| `N121-Model-from-data.png` | Workspaces · Ontology, model proposed from a dataset | Workspaces › Ontology › Model | B-10 | — |
| `S11-Model-approved.png` | Workspaces · Ontology, approved concepts | Workspaces › Ontology › Model | B-10 | First day, step 7 |
| `S19-Model-data.png` | Workspaces · Ontology, data behind the model | Workspaces › Ontology › Model | B-10 | First day, step 10 |
| `N114-Model.png` | Workspaces · Ontology, model | Workspaces › Ontology › Model | B-10 | — |
| `N95-Model-pointing.png` | Workspaces · Ontology, model, pointing at a concept | Workspaces › Ontology › Model | B-10 | — |
| `N94-Model-concept.png` | Workspaces · Ontology, model, a concept selected | Workspaces › Ontology › Model | B-10 | — |
| `N113-Model-add.png` | Workspaces · Ontology, model, the + on a concept | Workspaces › Ontology › Model | B-10 | — |
| `N110-Model-concept-menu.png` | Workspaces · Ontology, model, the actions of a concept | Workspaces › Ontology › Model | B-10 | — |
| `E01-Concept-states.png` | Workspaces · Ontology, a concept and its states | Workspaces › Ontology › Model | B-10 | First month, step 7 |
| `N108-Model-new-concept.png` | Workspaces · Ontology, model, a concept added by hand | Workspaces › Ontology › Model | B-10 | — |
| `N109-Model-new-relationship.png` | Workspaces · Ontology, model, a relationship added by hand | Workspaces › Ontology › Model | B-10 | — |
| `N105-Model-concept-edit.png` | Workspaces · Ontology, model, a property added by hand | Workspaces › Ontology › Model | B-10 | — |
| `N107-Model-rename-impact.png` | Workspaces · Ontology, model, a state renamed: its impact | Workspaces › Ontology › Model | B-10 | — |
| `N92-Model-show-menu.png` | Workspaces · Ontology, model, Show menu | Workspaces › Ontology › Show menu | B-10 | — |
| `N93-Model-process.png` | Workspaces · Ontology, model, a process shown | Workspaces › Ontology › Show menu | B-10 | — |
| `N115-Model-show-processes.png` | Workspaces · Ontology, model, Show menu, two processes checked | Workspaces › Ontology › Show menu | B-10 | — |
| `N104-Model-processes.png` | Workspaces · Ontology, model, two processes shown | Workspaces › Ontology › Show menu | B-10 | — |
| `N103-Model-processes-map.png` | Workspaces · Ontology, two processes, process layout | Workspaces › Ontology › Show menu | B-10 | — |
| `S18-Bindings.png` | Workspaces · Ontology, bindings | Workspaces › Ontology › Data, proposals | B-11 | First day, step 10 |
| `N14-Ontology-bindings.png` | Workspaces · Ontology, bindings | Workspaces › Ontology › Data, bindings | B-11 | — |
| `N15-Ontology-coverage.png` | Workspaces · Ontology, coverage | Workspaces › Ontology › Data, coverage | B-11 | — |
| `N16-Ontology-datasets.png` | Workspaces · Ontology, datasets | Workspaces › Ontology › Data, datasets | B-11 | — |
| `S17-Discovery.png` | Workspaces · Ontology, discovery | Workspaces › Ontology › Discovery run | B-12 | First day, step 9 |
| `N117-Ontology-conformance.png` | Workspaces · Ontology, conformance | Workspaces › Ontology › Conformance | B-27 | — |
| `N118-Ontology-conformance-question.png` | Workspaces · Ontology, conformance, a question from the data | Workspaces › Ontology › Conformance | B-27 | — |
| `N119-Ontology-conformance-report.png` | Workspaces · Ontology, conformance report | Workspaces › Ontology › Conformance report | B-27 | — |
| `S21-Business-logic.png` | Workspaces · Ontology, business logic | Workspaces › Ontology › Business logic, metrics | B-14 | First day, step 11 |
| `N17-Ontology-rules.png` | Workspaces · Ontology, business logic, rules | Workspaces › Ontology › Business logic, rules | B-14 | — |
| `N124-Ontology-measures-from-BI.png` | Workspaces · Ontology, business logic, proposals from a BI model | Workspaces › Ontology › Business logic, proposals | B-14 | — |
| `S20-New-metric.png` | Workspaces · New metric | Workspaces › Ontology › Metric | B-16 | First day, step 11 |
| `S22-New-rule.png` | Workspaces · New rule | Workspaces › Ontology › Rule | B-15 | First day, step 12 |
| `S23-Test-and-release.png` | Workspaces · Ontology, test and release | Workspaces › Ontology › Test and release | B-17 | First day, step 13 |
| `S24-Release-in-test.png` | Workspaces · Release, in Test | Workspaces › Ontology › Release | B-18 | First day, step 14 |
| `S25-Release-live.png` | Workspaces · Release, Live | Workspaces › Ontology › Release | B-18 | First day, step 14 |
| `N18-Connections.png` | Workspaces · Ontology, connections | Workspaces › Ontology › Connections | B-19 | — |
| `N19-Settings.png` | Workspaces · Ontology, settings | Workspaces › Ontology › Settings | B-60 | — |

## Workspaces · Data

| File | What it shows | Window | Page | Walk |
|---|---|---|---|---|
| `S12-Data-source-connection.png` | Workspaces · New data source, step 1 of 3 | Workspaces › Data source › New data source | B-30 | First day, step 8 |
| `S13-Data-source-scope.png` | Workspaces · New data source, step 2 of 3 | Workspaces › Data source › New data source | B-30 | First day, step 8 |
| `S14-Data-source-limits.png` | Workspaces · New data source, step 3 of 3 | Workspaces › Data source › New data source | B-30 | First day, step 8 |
| `S15-Data-source.png` | Workspaces · Data source, connected | Workspaces › Data source › Overview | B-31 | First day, step 8 |
| `N20-Data-source-tables.png` | Workspaces · Data source, tables | Workspaces › Data source › Tables | B-31 | — |
| `N21-Data-source-checks.png` | Workspaces · Data source, checks | Workspaces › Data source › Checks | B-31 | — |
| `N22-Data-source-drift.png` | Workspaces · Data source, drift | Workspaces › Data source › Drift | B-31 | — |
| `N23-Data-source-limits.png` | Workspaces · Data source, limits | Workspaces › Data source › Limits | B-31 | — |
| `N24-Data-source-query-history.png` | Workspaces · Data source, query history | Workspaces › Data source › Query history (Should) | B-31 | — |
| `N25-New-dataset.png` | Workspaces · New dataset | Workspaces › Dataset › New dataset | B-32 | — |
| `S16-Dataset.png` | Workspaces · Dataset | Workspaces › Dataset › Tables | B-33 | First day, step 9 |
| `N26-Dataset-history.png` | Workspaces · Dataset, history | Workspaces › Dataset › History | B-33 | — |
| `N27-New-dataflow.png` | Workspaces · New dataflow | Workspaces › Dataflow › New dataflow (version 1.1) | B-34 | — |
| `N28-Dataflow-flow.png` | Workspaces · Dataflow, flow | Workspaces › Dataflow › Flow (version 1.1) | B-35 | — |
| `N29-Dataflow-runs.png` | Workspaces · Dataflow, runs | Workspaces › Dataflow › Runs (version 1.1) | B-35 | — |
| `N30-Dataflow-history.png` | Workspaces · Dataflow, history | Workspaces › Dataflow › History (version 1.1) | B-35 | — |

## Workspaces · Process, agent, action

| File | What it shows | Window | Page | Walk |
|---|---|---|---|---|
| `N31-New-process.png` | Workspaces · New process | Workspaces › Process › New process | B-70 | — |
| `N122-New-process-from-data.png` | Workspaces · New process, from the data | Workspaces › Process › New process | B-70 | — |
| `N100-Process-designed.png` | Workspaces · Process, map drawn from knowledge | Workspaces › Process › Map | B-71 | — |
| `N123-Process-from-data.png` | Workspaces · Process, map proposed from the data | Workspaces › Process › Map | B-71 | — |
| `N99-Process-map.png` | Workspaces · Process, map | Workspaces › Process › Map | B-71 | First month, step 8 |
| `N111-Process-add.png` | Workspaces · Process, map, the + on a step | Workspaces › Process › Map | B-71 | — |
| `N112-Process-add-step.png` | Workspaces · Process, map, a step added in place | Workspaces › Process › Map | B-71 | — |
| `N106-Process-transition-edit.png` | Workspaces · Process, map, a step edited by hand | Workspaces › Process › Map | B-71 | — |
| `N102-Process-list.png` | Workspaces · Process, the list of processes | Workspaces › Process › Map | B-71 | — |
| `N32-New-agent.png` | Workspaces · New agent | Workspaces › Agent › New agent | B-40 | — |
| `N129-New-agent-built-elsewhere.png` | Workspaces · New agent, built elsewhere | Workspaces › Agent › New agent | B-40 | — |
| `E03-Agent-trigger.png` | Workspaces · Agent contract | Workspaces › Agent › Contract | B-41 | First month, step 11 |
| `N130-Agent-contract-agents.png` | Workspaces · Agent built elsewhere, contract | Workspaces › Agent › Contract | B-41 | — |
| `N33-Agent-activity.png` | Workspaces · Agent, activity | Workspaces › Agent › Activity | B-41 | — |
| `N131-Agent-activity-task.png` | Workspaces · Agent, activity with a task from another agent | Workspaces › Agent › Activity | B-41 | — |
| `N34-Agent-approvals.png` | Workspaces · Agent, approvals | Workspaces › Agent › Approvals | B-41 | — |
| `N35-Agent-tests.png` | Workspaces · Agent, tests | Workspaces › Agent › Tests | B-41 | — |
| `N36-Agent-cost.png` | Workspaces · Agent, cost | Workspaces › Agent › Cost | B-41 | — |
| `N37-Agent-connection-details.png` | Workspaces · Agent built elsewhere, connection details | Workspaces › Agent › Connection details | B-41 | — |
| `N38-New-action.png` | Workspaces · New action | Workspaces › Action › New action | B-80 | — |
| `E04-Action.png` | Workspaces · Action definition | Workspaces › Action › Definition | B-81 | First month, step 10 |
| `N39-Action-activity.png` | Workspaces · Action, activity | Workspaces › Action › Activity | B-81 | — |
| `N40-Action-tests.png` | Workspaces · Action, tests | Workspaces › Action › Tests | B-81 | — |

## Catalog

| File | What it shows | Window | Page | Walk |
|---|---|---|---|---|
| `N02-Catalog-items.png` | Catalog · Items | Catalog › Items | G-04 | — |
| `N48-Catalog-domain-products.png` | Catalog · Domain products | Catalog › Domain products | G-05 | — |
| `N49-Catalog-concepts.png` | Catalog · Concepts | Catalog › Concepts | G-08 | — |
| `N50-Catalog-relationships.png` | Catalog · Relationships | Catalog › Relationships | G-08 | — |
| `N51-Catalog-rules.png` | Catalog · Rules | Catalog › Rules | G-03b | — |
| `N52-Catalog-metrics.png` | Catalog · Metrics | Catalog › Metrics | G-03b | — |
| `N53-Catalog-bindings.png` | Catalog · Bindings | Catalog › Bindings | G-09 | — |
| `N54-Catalog-lineage.png` | Catalog · Lineage | Catalog › Lineage | G-07 | — |
| `N55-Catalog-connection-map.png` | Catalog · Connection map | Catalog › Connection map | G-04 | — |

## Apps

| File | What it shows | Window | Page | Walk |
|---|---|---|---|---|
| `N42-Apps.png` | Apps | Apps › Apps | U-01 | — |
| `S36-Ask-start.png` | Apps · Ask, start | Apps › Ask | U-02 | First day, step 20 |
| `S37-Certified-answer.png` | Apps · Ask, a certified answer | Apps › Ask | U-02 | First day, step 21 |
| `S38-How-worked-out.png` | Apps · Ask, how this was worked out | Apps › Ask | U-02 | First day, step 22 |
| `S39-Generated-answer.png` | Apps · Ask, a generated answer | Apps › Ask | U-02 | First day, step 23 |
| `S40-Refusal.png` | Apps · Ask, a question without data | Apps › Ask | U-02 | First day, step 24 |
| `S43-Flag.png` | Apps · Ask, flag an answer | Apps › Flag answer | U-02 | First day, step 26 |
| `S41-Metrics.png` | Apps · Metrics | Apps › Metrics | U-03 | First day, step 25 |
| `S42-Metric.png` | Apps · A metric | Apps › Metric | U-04 | First day, step 25 |
| `S46-My-agents.png` | Apps · My agents | Apps › Agents | U-05 | First day, step 28 |
| `S45-New-personal-agent.png` | Apps · New personal agent | Apps › New personal agent | U-09 | First day, step 28 |
| `N43-My-agent.png` | Apps · My agent | Apps › My agent | U-10 | — |
| `S55-Approval.png` | Apps · Approvals | Apps › Approvals | U-06 | First month, step 15 |
| `N44-Approval.png` | Apps · Approval | Apps › Approval | U-07 | — |
| `S44-Model-words.png` | Apps · Model | Apps › Model, words | U-08 | First day, step 27 |
| `N45-Model-canvas.png` | Apps · Model, canvas | Apps › Model, canvas | U-08 | — |
| `N46-Record.png` | Apps · Record | Apps › Record | U-11 | — |
| `S47-Phone.png` | Apps · The app on a phone | Apps › Ask on a phone | U-02 | First day, step 29 |
| `N47-Approval-phone.png` | Apps · Approval on a phone | Apps › Approval on a phone | U-07 | — |

## Monitor

| File | What it shows | Window | Page | Walk |
|---|---|---|---|---|
| `N56-Monitor-agents.png` | Monitor · Agents, registry | Monitor › Agents, registry | G-10 | — |
| `N57-Monitor-personal-agents.png` | Monitor · Agents, personal agents | Monitor › Agents, personal agents | G-10 | — |
| `N58-Monitor-unregistered-callers.png` | Monitor · Agents, unregistered callers | Monitor › Agents, unregistered callers | G-10 | — |
| `N59-Monitor-actions.png` | Monitor · Actions | Monitor › Actions | G-14 | — |
| `N03-Monitor-approvals.png` | Monitor · Approvals | Monitor › Approvals | G-12 | — |
| `N60-Monitor-quality.png` | Monitor · Quality | Monitor › Quality | G-09 | — |
| `N61-Monitor-cost.png` | Monitor · Cost | Monitor › Cost | G-15 | — |

## Governance

| File | What it shows | Window | Page | Walk |
|---|---|---|---|---|
| `N62-Governance-overview.png` | Governance · Overview | Governance › Overview | G-01 | — |
| `N63-Governance-releases.png` | Governance · Releases | Governance › Releases | G-06 | — |
| `N64-Governance-recommendations.png` | Governance · Recommendations | Governance › Recommendations | G-13 | — |
| `N65-Governance-value-ledger.png` | Governance · Value, ledger | Governance › Value, ledger | G-03 | — |
| `N66-Governance-value-health.png` | Governance · Value, coverage and health | Governance › Value, coverage and health | G-03 | — |
| `S49-Demand.png` | Governance · Value, demand | Governance › Value, demand | G-03 | First day, step 30 |
| `N67-Governance-value-report.png` | Governance · Value report | Governance › Value report | G-03 | — |
| `N68-Governance-audit-log.png` | Governance · Audit log | Governance › Audit log | G-17 | — |
| `N69-Governance-evidence-packs.png` | Governance · Evidence packs | Governance › Evidence packs | G-18 | — |

## Admin portal and operator's portal

| File | What it shows | Window | Page | Walk |
|---|---|---|---|---|
| `N70-Admin-users.png` | Admin portal · Users | Admin portal › Users | G-16 | — |
| `N71-Admin-groups.png` | Admin portal · Groups | Admin portal › Groups | G-16 | — |
| `N72-Admin-roles.png` | Admin portal · Roles and scopes | Admin portal › Roles and scopes | G-16 | — |
| `N73-Admin-row-level-security.png` | Admin portal · Row-level security | Admin portal › Row-level security | G-16 | — |
| `N74-Admin-restricted-properties.png` | Admin portal · Restricted properties | Admin portal › Restricted properties | G-16 | — |
| `N75-Admin-organization.png` | Admin portal · Organization | Admin portal › Organization | G-19 | — |
| `N04-Admin-policies.png` | Admin portal · Policies | Admin portal › Policies | G-19 | — |
| `N76-Admin-single-sign-on.png` | Admin portal · Single sign-on | Admin portal › Single sign-on | G-19 | — |
| `N77-Admin-provisioning.png` | Admin portal · Provisioning | Admin portal › Provisioning | G-19 | — |
| `N78-Admin-data-processing.png` | Admin portal · Data processing | Admin portal › Data processing | G-19 | — |
| `N79-Admin-channels.png` | Admin portal · Channels | Admin portal › Channels | G-19 | — |
| `N80-Operator-organizations.png` | Operator’s portal · Organizations | Operator's portal › Organizations | O-01 | — |
| `N81-Operator-audit-log.png` | Operator’s portal · Platform audit log | Operator's portal › Platform audit log | O-01 | — |
