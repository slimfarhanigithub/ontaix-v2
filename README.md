# Ontaix V2

The place where a company describes how its business works once, in its own words, and where
everything that uses this description is governed: people, data, metrics and AI agents.
"Business as a product", above the data, AI and agent platforms a company already has.

As in Power BI, an organization is arranged in workspaces. A workspace holds nine types of item,
in four families — data: data source, dataflow, dataset; meaning: knowledge, ontology; work:
process, agent, action; use: app — arranged in folders. Business users open the apps published
to them. The product starts empty: its first user creates everything.

This folder is the project kit. The documents come first; the code arrives with wave 0.

## Version

Kit of 17 December 2026, eighth issue. It holds 344 requirements — 323 for version 1,
2 more if their condition is met, 10 for version 1.1, 9 for later — 155 user stories with 624
acceptance criteria, 80 pages, 195 decisions and 54 assumptions, with 183 screens: every window of
the product. It replaces every earlier copy of the kit.

What this issue brings, all of it asked by the owner from 3 to 17 December 2026:

- one shell for everyone and a rail of eight areas — Home, Inbox, Workspaces, Catalog, Apps,
  Monitor, Governance, Admin portal — in place of the three interfaces (D-156);
- the process on the ontology: a process shown on the model, one switch to the process view, read
  from left to right with one shape for each kind, steps with their verb, triggers between
  concepts and between processes, several processes at once (D-157, D-158, D-189 to D-195);
- the panel of a concept with everything in it, the same panel beside the concept on pointing,
  a "+" on the canvas, and every change possible by hand (D-188, D-193, D-194);
- a precise path from a transcript to what is generated: a topic, the result of every sentence,
  statements with their parts and their origin, a question and never a guess, a confidence
  computed from four checks, and what is prepared for each item (D-164 to D-173);
- the check of what people said against the data, with an owner who resolves each gap, and a
  model, a process and metrics proposed from data (D-160 to D-163);
- the export of an ontology in OWL, an open standard (D-159);
- agents built elsewhere under the grant each platform needs, and tasks between agents in both
  directions over the A2A standard, with no more rights than both contracts allow (D-174 to
  D-185, D-187);
- the NVIDIA engine replaced only with the owner's approval (D-186);
- every window drawn: 183 screens, and the motion between the model and the process view;
- the plan: version 1 in nine waves and thirty-four weeks, version 1.1 by week 39, both
  estimates (D-187, A-051).

Earlier issues, in short: nine types of item, states, triggers and actions, one editor pattern,
one definition per item with its Git repository, the market's words, a product that starts empty
(seventh issue, D-135 to D-155); nothing says which tools design or build the product (sixth
issue, D-134); English only, and what a client signs a contract for (fifth issue, D-131 to
D-133); the audit against mature platforms (D-112 to D-130); the pass for coherence and
completeness and the rule on who approves what (D-099 to D-111); the audit of every window and
the rule "realistic, nothing invented" (D-087 to D-098).

## Start

1. Put this folder at `C:\Users\Slim\source\Ontaix V2`, next to `Ontaix`.
2. Open it in VS Code and open your coding agent.
3. Paste the content of `docs/prompts/00-launch.md` and send it.
4. The work runs only while the coding agent runs on this computer. When it has stopped — a closed
   session, a computer that slept, a usage limit — open it again in the same folder and paste the
   content of `docs/prompts/01-resume.md`.

At any time, `docs/reports/status.md` says where the work stands.

The orchestrator then sets up the repository, carries over what already works from Ontaix v1,
forms the team and starts wave 0. It contacts the owner only for a sign-in, a spend above budget,
a change of scope, a name, a blocked gate, or a change of engine.

## Documents

| File | What it holds |
|---|---|
| `AGENTS.md` | The rules for the agents. The six rules that outrank everything. |
| `docs/00-vision.md` | The product vision, what it does and the value it brings. |
| `docs/01-product-requirements.md` | Roles, scope of version 1, numbered requirements. |
| `docs/02-user-stories.md` | Epics and user stories by wave: what each brings, its acceptance criteria, its requirements and its pages. |
| `docs/03-ux-specification.md` | The owner's design principles, the visual language and the canvas, layout, navigation, every page with its states, the editor of each item, and the wording and format standard. |
| `docs/04-architecture.md` | Components, data model, flows, security, deployment. |
| `docs/05-test-and-quality-plan.md` | The reference data, the six proofs, definition of done. |
| `docs/06-delivery-plan.md` | The team, the waves, the gates, and the thirty-four weeks of version 1, which are an estimate. |
| `docs/07-decisions-and-assumptions.md` | Every decision taken and every assumption made. |
| `docs/08-carry-over-from-ontaix-v1.md` | What comes from Ontaix v1, Apollo and the engine. |
| `docs/09-how-it-works-and-components.md` | How the product works end to end, its components, the best of the three sources, and the research behind them with its sources. |
| `docs/10-the-first-day.md` | The owner's acceptance scenario: thirty steps from the first sign-in to a published app, then the business user. Also a nightly test. |
| `docs/11-owner-requests.md` | Every request of the owner, in his words, with the requirements, the stories, the pages and the wave that deliver it. |
| `docs/12-the-first-month.md` | The second scenario: what came back from the first day, a process measured, an action, an agent of the team, an approval, a recommendation, the value report, the repository, the check against the data, and a task between two agents. |
| `design/screens/` | Every window of the product as a picture, in the order of the rail, with the list of what each one shows. |
| `design/motion/` | The change between the model and the process view, as a page that plays it. |
| `docs/prompts/00-launch.md` | The launch prompt. |
| `docs/prompts/01-resume.md` | The prompt that resumes the work after a stop. |
| `tools/check-kit.py` | The cross-check of these documents: it fails when a requirement, a story or a page stands alone, or when a number written here is no longer true. |

## Where things come from

- **Ontaix v1** (`C:\Users\Slim\source\Ontaix`, commit `3c819e0`, 2026-11-10): the code that
  already works — capture, proposals and approval, versions, audit, export, sign-in, the Studio and
  its design system. Carried over as code.
- **Palantir and Microsoft Fabric**: read as documentation, for ideas and for words — states,
  transitions, actions and triggers; one interface for applications and agents; the names a
  client already knows.
- **Apollo**: ideas only, rebuilt as new code — durable approvals, a hash-chained audit log, the
  agent trace, knowledge confirmed by a person, and the rule that a model selects while the
  platform compiles the query. No source file is copied.
- **NVIDIA Auto Ontology** (Apache-2.0): the engine, behind our own interface: it drafts the model
  from the data and the query of a question. It is tested in wave 0 and is replaced or reduced
  only with the owner's approval (D-186). Its checks, its model roles and its open exchange
  format are kept as ideas in any case.
