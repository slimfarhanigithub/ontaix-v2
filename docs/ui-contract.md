# Ontaix V2 — UI Contract

This is the contract of the Studio for the shell, the area Workspaces, the editor of an ontology (Model) and every page of waves 0 and 1. It turns `docs/03-ux-specification.md` into exact regions, components, routes, texts and selectors. The Front end builds from it, the screenshot and end-to-end suites test against it, and the UX reviewer checks a screen against it. The contract of Ontaix v1 is kept, read-only, in `docs/v1/ui-contract.md`; its canvas, proposal bar and keyboard rules hold in V2 wherever this file does not replace them.

Order of authority, highest first: the six rules of `AGENTS.md` section 1; `docs/03-ux-specification.md`; this file; the pictures of `design/screens/`. The specification wins on behaviour and on every state a picture does not show; the renderer of v1 wins on the canvas; a picture wins on layout only where it agrees with both. A picture adds no feature: what it shows and no requirement describes is listed in section 13 and becomes a decision in `docs/07-decisions-and-assumptions.md`, never a feature.

The look is `apps/studio/src/design/tokens.css` and `docs/design-system.md`, unchanged. This file names tokens by role (`--accent`, `--human-text`) and never a raw value. The layout dimensions of section 2 are dimensions of the shell stylesheet, not design tokens.

## 1. Conventions

### 1.1 One Message Catalogue

- Every visible string, every ARIA label, every title and every toast comes from one English catalogue, `apps/studio/src/i18n/en/`, one file per area: `common.ts`, `status.ts`, `state.ts`, `shell.ts`, `command.ts`, `editor.ts`, `account.ts`, `operator.ts`, `home.ts`, `inbox.ts`, `workspaces.ts`, `model.ts`, `data.ts`, `release.ts`, `catalog.ts`, `monitor.ts`, `governance.ts`, `admin.ts`, and `canvas.ts`, carried from v1, for what the renderer draws on the canvas. No component holds a literal string. The product is in English only (D-131): the French and German catalogues of v1 and the language menu leave the build.
- A key is `area.page.element`, lower camel case after the area: `workspaces.workspace.empty.title`. The texts of this file are given as `key` = `Text`. A key named in this file is a published interface between the Front end, the suites and Help: it is not renamed without a line in `docs/07`.
- Parameters are written `{name}` and are always values, never sentences: `{count}`, `{name}`, `{workspace}`, `{date}`. A parameter that holds content written by a person or read from a client system is rendered as text, never as markup.
- Plurals use `Intl.PluralRules('en')` with the suffixes `.one` and `.other`: `model.changes.rejectAll.title.one` = `Reject 1 proposal?`, `.other` = `Reject {count} proposals?`. One exception: the keys of `canvas.ts`, carried from v1, keep their plural inside the key (`{n, plural, one {# concept} other {# concepts}}`), because the renderer of v1 formats them so (section 10.1).
- Dates, times, numbers, percentages and amounts are never written in a string. They pass through `apps/studio/src/i18n/format.ts` in `en-GB` with the person's time zone: a date and time reads `25 Nov 2026, 15:24`; a date `25 Nov 2026`; a period `1–25 Nov 2026`; a number `12,480`; a percentage `96.6%`; an amount `€40`; a rate `50 runs/day`. Relative time (`2 hours ago`) is used only for a live status, with the full date in its `title`.
- An empty value is `—` (`common.empty`).
- Each string obeys UX specification section 10: a label is a noun; an action starts with a verb or is an adjective and a noun, and has no article; sentence case; no end punctuation on a heading, label, button, column header or status; no exclamation mark; a message to the person is a short sentence that says "you" and never "I" or "we"; the words demo, sample, test data, lorem, magic and AI-powered never appear. The suite "Wording and format" reads the catalogue on every pull request.

### 1.2 Statuses

A status is a badge from one list, defined once in `status.ts` and drawn by `StatusBadge` (section 4.2). Colour never carries the meaning alone: the badge always shows its word. The tone of each status follows the colour meanings of UX specification section 2: gold for what waits for a person, blue for what a machine is doing, green for pass, red for failure, neutral for the rest.

| Key | Text | Tone | Tokens (background, text) |
|---|---|---|---|
| `status.draft` | Draft | Neutral | `--chip`, `--text-2` |
| `status.proposed` | Proposed | Waiting for a person | `--human-soft`, `--human-text` |
| `status.approved` | Approved | Pass | `--good-soft` with a `--good` dot, `--text` |
| `status.inTest` | In test | Machine | `--info-chip`, `--info-text` |
| `status.live` | Live | Pass | `--good-soft` with a `--good` dot, `--text` |
| `status.published` | Published | Pass | `--good-soft` with a `--good` dot, `--text` |
| `status.deprecated` | Deprecated | Neutral | `--chip`, `--text-2` |
| `status.atRisk` | At risk | Failure | `--danger-soft`, `--danger` |
| `status.blocked` | Blocked | Failure | `--danger-soft`, `--danger` |
| `status.rejected` | Rejected | Failure | `--danger-soft`, `--danger` |
| `status.retired` | Retired | Neutral | `--chip`, `--text-2` |
| `status.paused` | Paused | Neutral | `--chip`, `--text-2` |
| `status.passed` | Passed | Pass | `--good-soft` with a `--good` dot, `--text` |
| `status.failed` | Failed | Failure | `--danger-soft`, `--danger` |
| `status.running` | Running | Machine | `--info-chip`, `--info-text` |
| `status.waiting` | Waiting | Waiting for a person | `--human-soft`, `--human-text` |
| `status.expired` | Expired | Neutral | `--chip`, `--text-2` |
| `status.open` | Open | Waiting for a person | `--human-soft`, `--human-text` |
| `status.resolved` | Resolved | Pass | `--good-soft` with a `--good` dot, `--text` |

The statuses of later waves (Synced, Uncommitted, Excluded, Ready, Question, Conflict, Confirmed, Contradicted, No data, Merged) join the same file with their wave. Deprecated always carries its date and, where there is one, its replacement, in its `title` and in Details. A status outside this list is a defect.

### 1.3 Selectors For The Suites

The screenshot and end-to-end suites find an element by its role and its accessible name first (`getByRole('button', { name: 'New' })`), because that is also what a screen reader finds. Where a name holds content (an item name, a count) or is not unique on the page, the element carries a `data-testid` from this file. Rules:

- A `data-testid` is kebab case, names what the element is and never how it looks: `rail-item-workspaces`, not `red-tile`. It is stable across waves and is not renamed without a line in `docs/07`.
- Every page root carries `data-page` with its page identifier (`data-page="B-02"`) and `data-state` with one of `loading`, `ready`, `empty`, `filtered-empty`, `partial`, `error`, `no-permission`, `not-found`, `no-data`, `unavailable`. The suites wait on `data-state`, never on a timer.
- A row of a table carries `data-row-id` with the identifier of what it shows; a menu item carries `data-action` with the name of its action (`rename`, `move`, `delete`).
- No selector depends on a class name, a position, a colour or a text that comes from data.

### 1.4 Screenshot Scenes

Every page of this file is a set of scenes in `tests/screenshots/`, one per state the page can reach in its wave, each at 360, 1024 and 1440 px wide (test plan section 2). A scene is named `<page id>-<state>[-<variant>]`, for example `B-02-empty`, `B-10-ready-concept-selected`. The baselines are named `<scene>-light-<width>x<height>-<platform>.png` as in v1. A scene is built through the product, from an empty organization, by the harness: no fixture is injected into the Studio (D-153, D-093). A visible difference is a defect unless a line in `docs/07` decided it.

## 2. Layout System

### 2.1 Regions

```mermaid
flowchart TB
  header["Header — 48 px<br/>product name · search · help (W4) · person"]
  subgraph body[" "]
    direction LR
    rail["Rail<br/>76 px<br/>areas"]
    panel["Panel<br/>216 px, can be folded<br/>second level"]
    work["Work area<br/>page header 64 px<br/>content"]
    inspector["Inspector<br/>376 px, 320–520 px<br/>can be folded"]
  end
  header --> body
```

| Region | Element and role | Size | `data-testid` |
|---|---|---|---|
| Header | `header` (`role="banner"`) | 48 px high, full width | `shell-header` |
| Rail | `nav` named `shell.rail.label` = `Areas` | 76 px wide, full height under the header; never folds | `shell-rail` |
| Panel | `nav` named after the area or the item (`Workspaces`, `Operations`) | 216 px wide; folds to 0 | `shell-panel` |
| Work area | `main` | the rest | `shell-main` |
| Page header | the first child of `main`: breadcrumb, `h1`, status, actions | 64 px high | `page-header` |
| Inspector | `aside` (`role="complementary"`) named `shell.inspector.label` = `Inspector` | 376 px by default, resizable from 320 to 520 px; folds to 0 | `shell-inspector` |

Surfaces are separated by `--border` hairlines, never by a shadow. The rail and the panel sit on `--surface-2`, the work area on `--bg`, the page header and the inspector on `--surface`. The active rail item and the active panel entry use the pairing of design system section 3.8: `--chip` with a 3 px `--accent` bar on the left. On the rail the bar sits on the rail's outer edge, in the 6 px gutter outside the 64 px tile, at the tile's height, so a label as wide as the tile clears it (section 2.3, decision 73); on a panel entry it sits on the entry's left edge.

A page that has no inspector (Home, Inbox lists without selection, a creation page, the pages of the Admin portal) lets the work area take the width. A page never shows an empty inspector: with nothing selected the inspector shows what the page is about (section 5.3), or it is absent.

### 2.2 Header

From left to right:

| Element | Content | Behaviour | Selector |
|---|---|---|---|
| Product name | The wordmark: an `--accent` dot and `shell.header.product` = `Ontaix`. No tagline (it appears on the sign-in pages only). | A link to the first page of the person: Home from wave 1, Workspaces in wave 0. | `link` named `Ontaix` |
| Search | A field, 560 px at most, centred: the search icon, the placeholder `shell.header.search` = `Search` and the key `shell.header.searchKey` = `Ctrl K` (`⌘ K` on a Mac). | A click, a focus with Enter, or Ctrl or Cmd + K opens the command menu (section 6). It never searches by itself. | `button` named `Search`; `shell-search` |
| Help | Wave 7, with US-148. Absent before (UX specification section 3). | — | — |
| Person | A 32 px round button with the person's initials on `--human-soft`, named `shell.header.person` = `Account menu`. | Opens the account menu (section 2.8). | `shell-person` |

No role, environment, organization or version is written in the header. The header never changes with the page.

### 2.3 Rail

- One item per area the person may open, in this order: Home, Inbox, Workspaces, Catalog, Apps, Monitor, Governance; Admin portal stands alone at the bottom. An area the person may not open is absent, and so is an area with no page in the current wave (section 3.2).
- An item is an icon (20 px line icon, `currentColor`) with its name under it, 11 px, centred, in a 64 × 52 px tile, centred in the 76 px rail. The active item takes the active pairing: the tile on `--chip`, and the 3 px `--accent` bar at the left edge of the rail (x 0 to 3 px), outside the tile, never over the icon or the name; the others are `--text-2` and `--hover` on hover.
- Inbox carries the count of what waits for the person, a badge on `--human-text` with `--bg` text (gold: it waits for a person), absent at 0 and written `99+` above 99. Its accessible name is `shell.rail.inboxCount` = `Inbox, {count} waiting`.
- A click opens the area on the last page the person opened in it (US-001), or on its first page.
- Each item is a link with `aria-current="page"` when active, and `data-testid="rail-item-<area>"`, where area is `home`, `inbox`, `workspaces`, `catalog`, `apps`, `monitor`, `governance`, `admin`.

| Key | Text |
|---|---|
| `shell.rail.home` | Home |
| `shell.rail.inbox` | Inbox |
| `shell.rail.workspaces` | Workspaces |
| `shell.rail.catalog` | Catalog |
| `shell.rail.apps` | Apps |
| `shell.rail.monitor` | Monitor |
| `shell.rail.governance` | Governance |
| `shell.rail.admin` | Admin portal |

### 2.4 Panel

- The panel holds the second level of the area: its pages, or the workspaces; inside an item, the sections of the item under a way back. It changes only when the person enters or leaves an area, a workspace, an item or an app, never with a selection.
- At its top, a heading in `--text-3`, 11 px: the name of the area (`Workspaces`) or, inside an item, the way back: a chevron and the name of the workspace or folder the item sits in (`shell.panel.back` names it for screen readers: `Back to {name}`). Inside an item, under the way back, the item head: its type icon, its name and its type (`Operations` / `Ontology`).
- An entry is a 36 px row: a 16 px icon, the label, and at the right a count in `--text-3` where this file gives one. At most nine entries; more are grouped under headings.
- Each entry is a link with `aria-current="page"` when active and `data-testid="panel-item-<id>"`, where id is the route segment of the entry (`model`, `data`, `items`).
- The panel is folded and unfolded with `shell.panel.fold` = `Fold panel` / `shell.panel.unfold` = `Unfold panel`, a 24 px button at the panel's bottom; the choice is kept per person in the browser (`ontaix.panel.folded`). Home and Inbox have no panel.

### 2.5 Work Area And Page Header

- One page at a time. The page header is 64 px high, on `--surface`, with a `--border` under it, padding 0 24 px.
- Left, on two lines: the breadcrumb, 12 px `--text-3` (`nav` named `shell.breadcrumb.label` = `Breadcrumb`, each part a link but the last, separated by `›`; when it is longer than four parts the middle folders fold into `…`, which opens a menu of them); then the title (`h1`, 18 px, weight 600, `--text`), followed by the status badge and the version where the object has them.
- Right: at most one primary action and two secondary actions, then one ⋯ button when more actions exist (section 4.5). The primary action is an `--accent` button, or a gold `--human-text` button when it is an approval (Approve, Certify, Go Live).
- The content scrolls under the page header; the page header stays.

### 2.6 Inspector

- Docked at the right, never over the work area at 1280 px and above. It opens with what is selected in the work area and keeps its width per person (`ontaix.inspector.width`).
- At its top, at most three tabs (`role="tablist"`), 44 px high, the active one underlined in `--accent`. A tab may show a count (`Changes 4`).
- Under the tabs, the content of the selection: a title block (the kind in `--text-3`, the name in 18 px), the property list (section 4.3), then sections.
- It is folded with `shell.inspector.fold` = `Fold inspector` and unfolded with `shell.inspector.unfold` = `Unfold inspector`, a 24 px button at its top left edge, and with the key P. A resize handle on its left edge (`role="separator"`, `aria-orientation="vertical"`, `aria-valuemin="320"`, `aria-valuemax="520"`, named `shell.inspector.resize` = `Resize inspector`) moves by 16 px with the arrow keys.

### 2.7 What May Float

Only these, and nothing else, may lie over the work area. Each takes `--shadow-pop`, except dialogs, which take `--shadow-float` over `--scrim`.

| Surface | Where | Closed by |
|---|---|---|
| Proposal bar | Bottom centre of the picture of an editor (section 5.4) | Never closed |
| Menu or popover | Under or beside the control that opened it | Escape, a click outside, a choice |
| Card of a concept | Beside the concept pointed at, on the side with more room (UX specification section 8.1) | Leaving both the concept and the card |
| The two small boxes of the canvas | Anchored to their concept: new concept, relationship (v1) | × or Escape |
| Toast | Bottom right, 24 px from the edges, one at a time, stacked upward when several | After 5 seconds, or its × |
| Dialog | Centred, 480 px wide; it never holds a table | ×, Escape, Cancel |
| The command menu | A dialog, 640 px wide, 64 px from the top | Escape, a choice |
| The inspector as a sheet | Below 1280 px only (section 2.9) | Escape, its × |

Never: two inspectors, a dialog over a dialog, a panel over the canvas, a strip across the top of the canvas, a movable window, a browser `alert`, `confirm` or `prompt`.

### 2.8 Account Menu

Opened by the person button. A menu (`role="menu"`, named `shell.account.label` = `Account`), 280 px wide, right-aligned under the button:

1. A block that is not an item: the person's name (`--text`, 14 px) and their roles in the organization, joined by commas (`--text-3`, 12 px). Roles are listed in this order: Administrator, Governor, Owner, Builder, Auditor, Member.
2. A divider.
3. `shell.account.profile` = `Profile`, opens C-05.
4. `shell.account.switchOrganization` = `Switch organization`, only for an account in several organizations; the current organization's name sits at the right of the item in `--text-3`. Opens C-03.
5. `shell.account.showFirstSteps` = `Show first steps`, from wave 1, only while the first steps of Home are hidden and not yet finished (UX specification section 8.11).
6. A divider.
7. `shell.account.signOut` = `Sign out`.

Keys: Down and Up, Home and End, Enter and Space, Escape and a click outside close it and give the focus back to the person button.

### 2.9 Breakpoints

The layout has two breakpoints, 900 px and 1280 px (UX specification section 3). The suites take their pictures at 360, 1024 and 1440 px, one in each band.

| Width | Layout | Taken at |
|---|---|---|
| 1280 px and above | Header, rail, panel, work area and inspector, side by side. | 1440 px |
| 900 to 1279 px | The panel is folded. Unfolded, it never floats: it takes its 216 px beside the rail and pushes the work area aside. The inspector opens as a sheet over the right third of the work area, with a × at its top right (`shell.inspector.close` = `Close inspector`), closed by Escape. The sheet starts closed when a page opens and opens on a selection in the work area; closing it keeps the selection (decision 78). | 1024 px |
| Below 900 px | One region at a time. The header keeps the product name, a search button (icon only, named `Search`) and the person. The rail becomes a bar at the bottom, 56 px high, with the same items and names, Admin portal last. The panel is a menu opened by the title of the page (`shell.panel.open` = `Sections`). The inspector is a full-screen sheet with a × and a back arrow. Dialogs keep 8 px from the edges. A table of five columns or more shows one card per row, each cell with its column's header in front of the value. | 360 px |

Every action of Home and of the Inbox is reachable at 360 px (FR-USE-08). The other areas work one region at a time below 900 px; the canvas keeps the gestures of v1 (pinch, long press to select).

### 2.10 Keyboard

- Every action is reachable by keyboard; the focus ring is the global ring of the design system (`2.5px solid var(--link)`, 2 px offset). Tab order: header, rail, panel, page header, content, inspector. A skip link, first in the page (`shell.skipToContent` = `Skip to content`), moves the focus to `main`.
- Escape closes the top surface (menu, popover, card, small box, dialog, sheet, command menu) and gives the focus back to its origin; it goes no further.
- Shortcuts, shown in the command menu beside their action (UX specification section 13.1). A letter does nothing while the focus is in a field, while Ctrl, Alt or Meta is held (other than Ctrl or Cmd + K), or while a dialog is open.

| Key | Action | Where |
|---|---|---|
| Ctrl or Cmd + K | Open the command menu | Everywhere |
| P | Fold or unfold the inspector | Every page with an inspector |
| G | Open Governance | For a person who may open it |
| F | Full screen of the picture | Editors |
| A | Arrange | Ontology › Model |
| I | Import | Ontology › Model |
| D | Open the Domains filter | Ontology › Model |
| L | Open the Legend popover | Ontology › Model |

The key S of v1 does nothing: animation is one switch of the organization (D-172).

## 3. Areas, Roles And Pages

### 3.1 Who Sees Which Area

A person sees the union of the areas of their roles (FR-WSP-25, UX specification section 4).

| Area | Member | Builder | Owner | Governor | Auditor | Administrator |
|---|---|---|---|---|---|---|
| Home | Yes | Yes | Yes | Yes | Yes | Yes |
| Inbox | Yes | Yes | Yes | Yes | Yes | Yes |
| Workspaces | — | Yes | Yes | W0 only | — | Yes |
| Catalog | — | Yes | Yes | Yes | — | Yes |
| Apps | Yes | Yes | Yes | Yes | Yes | Yes |
| Monitor | — | Yes | Yes | Yes | — | Yes |
| Governance | — | — | Yes | Yes | Yes | — |
| Admin portal | — | — | — | — | — | Yes |

"Builders and above" of UX specification section 4 is read as Builder, Owner, Governor and Administrator; an Auditor reads Governance only (decision to log, section 13.1). The rail is computed by the API, never by the Studio from role names: `GET /v2/me` returns the areas the person may open, from wave 0. In wave 0 they come from the roles of v1; from wave 1 from roles on a scope (US-004).

In wave 0 a Governor also opens Workspaces, to read the Model and to approve in Changes, as v1 allowed: the Inbox, where approvals wait from wave 1 (US-130), does not exist yet. From wave 1 Workspaces leaves the Governor's rail, as the table says (decision 76).

### 3.2 Pages By Area And Wave

A page, a panel entry, a column or a menu item exists in the product only from the wave in which its server side works (`AGENTS.md` section 2). An area with no page in the wave is absent from the rail. The first page after sign-in is Workspaces in wave 0 and Home from wave 1.

| Area | Panel entries | Wave 0 | Wave 1 adds |
|---|---|---|---|
| Home | — (no panel) | — | H-01 |
| Inbox | — (no panel) | — | G-02 |
| Workspaces | The workspaces, also inside a workspace (its folders and items are in its table, decision 51); inside an item, its sections | B-02 (the workspace and its ontologies), B-09 (empty or ontology file), B-10, B-08 (ontology files) | B-01, B-03, B-04, B-05, B-06, B-07, B-08 (mapping, repeated import), B-09 (first domain product, owners, from a dataset), B-11, B-12, B-17, B-18, B-19, B-30, B-31, B-32, B-33, B-60, B-62; folders in B-02 |
| Catalog | Items · Domain products · Concepts · Relationships · Bindings; under Maps: Lineage · Connection map | G-05, G-08 (Concepts, Relationships) | G-04, G-07, G-09 (Bindings), G-05 complete |
| Apps | — | — | — (wave 3) |
| Monitor | Quality · Cost | G-15 (language-model cost) | G-09 (Quality: drift) |
| Governance | Overview · Releases · Audit log | G-01 (the figures of v1), G-17 (filter, search, export) | G-01 (coverage, open risks), G-06, G-17 (verify the chain) |
| Admin portal | Users · Groups · Roles and scopes · Row-level security · Restricted properties · Organization · Policies · Single sign-on · Data processing | G-19 (Organization and Policies, the settings of v1 that stay) | G-16, G-19 (Policies complete, Single sign-on, Data processing) |
| Outside the shell | — | C-01, C-03, C-04, C-05 (password), O-01 | C-01 (single sign-on, Forgot password), C-02, C-05 (two-step verification), C-06, O-01 (invitation of the first Administrator) |

Entries of later waves are absent, never disabled: Rules and Metrics of the Catalog (wave 2), Apps of the rail (wave 3), Agents, Actions and Approvals of Monitor (waves 4 and 5), Recommendations, Value and Evidence packs of Governance (wave 6), Provisioning (wave 7) and Channels (wave 5) of the Admin portal.

### 3.3 Routes

Every page, item, section and selection has an address; Back always works (UX specification section 4.4). The routes are a published interface.

| Route | Page |
|---|---|
| `/sign-in`, `/sign-in/forgot-password`, `/sign-in/reset/:token`, `/sign-in/two-step`, `/sign-in/organization`, `/invitation/:token` | C-01, C-01, C-01, C-02, C-03, C-06 |
| `/profile` | C-05 |
| `/home` | H-01 |
| `/inbox`, `/inbox/:entryId` | G-02 |
| `/workspaces` | B-01 |
| `/workspaces/:workspaceId`, `/workspaces/:workspaceId/folders/:folderId` | B-02 |
| `/workspaces/:workspaceId/members`, `/workspaces/:workspaceId/recycle-bin` | B-06, B-07 |
| `/workspaces/:workspaceId/new/:type` | B-09, B-30, B-32 (`ontology`, `data-source`, `dataset`); `?folder=` keeps the folder |
| `/workspaces/:workspaceId/items/:itemId/:section` | The editor of an item, on one section (`model`, `data`, `test-and-release`, `connections`, `settings`, `overview`, `tables`, `checks`, `drift`, `limits`, `history`) |
| `…/items/:itemId/model?concept=:conceptId&view=list` | B-10 with a concept selected, in the list view |
| `…/items/:itemId/import` | B-08 |
| `…/items/:itemId/discovery/:runId` | B-12 |
| `…/items/:itemId/releases/:releaseId`, `…/items/:itemId/releases/:releaseId/compare/:otherId` | B-18, its comparison |
| `/catalog/:page` | G-04, G-05, G-07, G-08, G-09 (`items`, `domain-products`, `concepts`, `relationships`, `bindings`, `lineage`, `connection-map`) |
| `/monitor/:page` | G-09, G-15 (`quality`, `cost`) |
| `/governance/:page` | G-01, G-06, G-17 (`overview`, `releases`, `audit-log`) |
| `/admin/:page` | G-16, G-19 (`users`, `groups`, `roles`, `row-level-security`, `restricted-properties`, `organization`, `policies`, `single-sign-on`, `data-processing`) |
| `/operator/:page` | O-01 (`organizations`, `audit-log`) |

An address the person may not open shows C-04 No access in place; an address that names nothing shows C-04 Not found. After sign-in, a deep link opens the page it names (US-001).

## 4. Shared Components

The components below live in `apps/studio/src/ui/`. Every page is built from them; a page that needs another kind of element names it here first. Props are given as TypeScript; `MessageKey` is a key of the catalogue, never a string.

### 4.1 Page State

Every page and every region that loads data renders through one component, so that every state has one look and one text.

```ts
interface Message { key: MessageKey; params?: Record<string, string | number | Date> }

type PageState =
  | { kind: 'loading' }
  | { kind: 'ready' }
  | { kind: 'empty'; title: Message; sentence?: Message; action?: Action }
  | { kind: 'filtered-empty'; onClearFilters: () => void }
  | { kind: 'partial'; missing: Message; onRetry: () => void }
  | { kind: 'error'; failed: Message; reference: string | null; onRetry: () => void }
  | { kind: 'no-permission'; what: Message; grantedBy: Message }
  | { kind: 'not-found' }
  | { kind: 'no-data'; canBind: 'bind' | 'ask-owner' }
  | { kind: 'unavailable'; line: Message };

interface PageStateViewProps {
  state: PageState;
  skeleton: ReactNode;   // the real layout in grey blocks, shown within 100 ms
  children: ReactNode;   // the content, rendered for 'ready' and above the line for 'partial'
}
```

The texts are in section 7. `data-state` on the page root follows `state.kind`.

- `sentence` of `empty` is required on every page whose empty state this contract gives a sentence; it is left out only where the contract gives the state one line and no sentence: the no-call state of Cost (G-15), whose title is `monitor.cost.none`.
- `failed` of `error` says what did not load, under the title: `state.failed` with `{page}` the page's title, or `state.failed.person` on the frame's error page (sections 7, 8.2).
- `reference` of `error` is the support reference the API returned with the failure. It is `null` only when the API returned none (the API of wave 0 returns none); the state then shows `state.error.sentenceNoReference` in place of `state.error.sentence`, and no reference line (section 7).
- `line` of `unavailable` is one of the `state.unavailable.*` messages of section 7 with its parameters: the page that knows what is down chooses it (`state.unavailable.dataSource` with `{name}` and `{date}`, or `state.unavailable.never` when the source was never reached).

### 4.2 Status Badge

`<StatusBadge status="live" />`. A round chip (`--radius-full`), 22 px high, 12 px text, padding 0 8 px, the tone of section 1.2. Props: `status: StatusKey`; `deprecatedOn?: Date`, `replacement?: string` (Deprecated only, shown in its `title`). Role `status`; no `data-testid`: the suites read the text.

### 4.3 Property List

`<PropertyList rows={…} />`. The facts about one object as label and value pairs, in one order everywhere: Type, Status, Owner, then what is specific, then Modified and Modified by (R12). A row is 38 px, the label at the left in `--text-2`, the value at the right in `--text`, a `--border` between rows. A figure uses tabular numerals; an identifier, a column path or a timestamp of a log uses `--font-mono`. An empty value is `—`. A row whose server side is not delivered in the wave is absent, never empty. Markup: `dl`, each row a `div` with `dt` and `dd`.

```ts
interface PropertyRow { label: MessageKey; value: ReactNode; id: string } // id becomes data-testid="property-<id>"
```

### 4.4 Data Table

One table component for every list (UX specification section 6; US-132): filter chips, a search field, sort on each header, a column chooser, 50 rows per page, CSV export, and selection with bulk actions that appear only while rows are selected.

```ts
interface DataTableProps<Row> {
  columns: Column<Row>[];             // header key, cell renderer, align: 'start' | 'end', sortable
  rows: Row[];
  rowId: (row: Row) => string;        // data-row-id
  state: PageState;
  filters?: FilterChip[];             // label key, count, active
  search?: { placeholder: MessageKey; value: string; onChange: (v: string) => void };
  selection?: { bulkActions: Action[] };
  rowMenu?: (row: Row) => Action[];   // the ⋯ of the row
  onOpen?: (row: Row) => void;        // Enter or a click on the row
  exportName?: string;                // file name of the CSV export, without date
}
```

- Headers are nouns (R13); numbers align at the end; the last column holds the ⋯ of the row.
- The footer reads `common.table.count` = `{shown} of {total}` and the pages `common.table.previous` = `Previous`, `common.table.next` = `Next`.
- `common.table.search` = `Search`; `common.table.columns` = `Columns`; `common.table.export` = `Export CSV`; `common.table.selected` = `{count} selected`; `common.table.clearSelection` = `Clear selection`.
- A selected row takes `--accent-soft`; a row under the pointer `--rowhover`.
- By wave: in wave 0 the lists carried from v1 (G-05, G-08, G-15, G-17) keep the features of v1 — search, filter, sort, pages, and the selection with bulk delete where v1 had it. The column chooser, the CSV export and the Workspace filter arrive in wave 1 with US-132, on every list.
- Markup: a `table` with `thead` and `tbody`; sortable headers carry `aria-sort`. `data-testid` is given by the page (`workspace-items`).

### 4.5 More Actions Menu

One ⋯ button holds every action beyond the primary action and two secondary ones (P11). A 32 px square button named `common.more` = `More actions`, `aria-haspopup="menu"`, `aria-expanded`. Its menu is the drawer's More actions menu of v1 (`docs/v1/ui-contract.md`, "Drawer More actions menu"): items with a 14 px icon and a label, groups separated by dividers, in a fixed order, the destructive ones last, in `--danger`. An item that opens a dialog ends with `…`. Keys as in v1. Each item carries `data-action`.

### 4.6 Dialog

Only to confirm, or for three fields or fewer (U3). Never a table, a list of rows to review, a wizard or a form with sections; never a dialog over a dialog. A confirmation states counts in its sentence ("12 items use it"); the rows behind the counts are shown in place, before the dialog opens (section 4.12). A dialog is `role="dialog"` with `aria-modal="true"`, named by its title; a × at the top right (`common.close` = `Close`), Escape, and Cancel beside the action (`common.cancel` = `Cancel`). It keeps the focus inside itself and gives it back to its origin. Its action names its effect (`Create`, `Delete for good`), red for a destructive action. A confirmation names its object in its title (`Delete Procurement?`).

### 4.7 Toast

One sentence and at most one action (`common.undo` = `Undo`, `common.open` = `Open`). Bottom right, `role="status"`, 5 seconds, a × named `Close`. An error that needs an action is never a toast: it stays on the page. A refusal of the API is a toast whose bold lead is `common.refused` = `Refused` and whose text is the `detail` of the Problem, as in v1.

### 4.8 Busy Button

A button that waits shows the small spinner before its label after 250 ms and is disabled until the answer comes; `aria-busy="true"` while it waits (v1 rule).

### 4.9 Step Page

A creation in steps (B-30). The steps are listed at the left of the page, 216 px wide, each with its number, its name and Done or the current mark; the person moves back freely by a click on a done step. The page keeps what was entered when the person leaves and comes back (stored per person and per creation, in the browser). One primary action at the bottom right: `common.continue` = `Continue` on every step but the last, the effect of the creation on the last (`Connect data source`); `common.back` = `Back` beside it from the second step. Above the form, the line that says where the item goes: `workspaces.create.location` = `Location` with the workspace and folder as value, and `workspaces.create.change` = `Change`, which opens Move to (B-04) in its choose mode.

### 4.10 Form

Labels above fields, help text below in `--text-3`, an error beside its field in `--danger` and summarised at the top (`common.form.errors.one` = `1 field needs a change`, `.other` = `{count} fields need a change`), each summary line a link to its field. A required field is marked by `common.form.required` = `Required` after its label, in `--text-3`, never by a star. The primary button names its effect.

### 4.11 Switch Row

A setting: its label, one helper line, and a switch in a fixed 88 px column aligned with the others (v1). The switch is `role="switch"` with `aria-checked`, and its state reads `common.enabled` = `Enabled` or `common.disabled` = `Disabled` beside it. A locked setting shows `common.locked` = `Always on` in place of the switch.

### 4.12 Impact Table

Shown before a rename, a delete or the removal of what others use (FR-MOD-11): a table Item, Type, Use, and under it who approves. Never in a dialog. It is shown in place: in the inspector, in the section of the element (a concept, a domain product, a binding), or on the Settings page of an item, or as a block above the list it concerns (a connection, a table of a dataset). The block ends with the action (`Propose`, or its effect in red); a dialog, if any, then only confirms with counts. Texts in section 9.10.

## 5. The Editor Pattern

One pattern for every type of item (UX specification section 8.20; US-158). Centre: the item drawn as what it is, built by acting on the picture. Right: one inspector with everything about what is selected. Bottom centre: the proposal bar. Every picture has a list view, one click away. The components live in `apps/studio/src/ui/editor/`. In wave 0 the pattern serves the ontology; in wave 1 also the data source and the dataset.

```mermaid
flowchart LR
  subgraph EditorLayout
    direction TB
    toolbar["PictureToolbar — 44 px, top of the picture, not floating; zoom and view switch at its end"]
    picture["PictureArea — the picture or the ListView"]
    bar["ProposalBar — floats bottom centre"]
  end
  EditorLayout --- Inspector["EditorInspector — tabs, property list, sections"]
```

### 5.1 Editor Layout

```ts
type EditorView = 'picture' | 'list';

interface EditorLayoutProps {
  item: { id: string; type: ItemType; name: string; status: StatusKey; version?: string };
  view: EditorView;
  onViewChange: (view: EditorView) => void;     // the address follows: ?view=list
  toolbar: ToolbarControl[];
  picture: ReactNode;
  list: ReactNode;                              // the same content and the same actions
  inspector: EditorInspectorProps;
  bar: ProposalBarProps | 'absent';             // 'absent' where the API offers no drafting for the type
  state: PageState;
}
```

The editor fills the work area under the page header: the toolbar, then the picture edge to edge. The section is chosen in the panel; Connections and Settings, the last two sections of every editor, are plain pages, not editors (sections 9.6 and 9.7). `data-testid`: `editor`, `editor-picture`, `editor-list`.

### 5.2 Picture Area And Toolbar

- The toolbar is 44 px high, at the top of the picture, on `--surface` with a `--border` under it; it never floats. Controls are pills, 30 px high: a label and, for a choice, its value in `--text-3` (`Show None`). Canvas actions sit in the toolbar; destinations sit in the panel (UX specification section 13).
- The last control of the toolbar group at the right is the view switch: `editor.view.picture` = `Picture` and `editor.view.list` = `List`, a segmented control (`role="radiogroup"`, named `editor.view.label` = `View`). For an ontology the two choices read `model.view.canvas` = `Canvas` and `model.view.list` = `List`.
- Zoom is one control of the toolbar, before the view switch (decision 5 of section 13.1): a pill showing the zoom as a percentage (`100%`), which opens a menu `editor.zoom.in` = `Zoom in`, `editor.zoom.out` = `Zoom out`, `editor.zoom.reset` = `Actual size`, `editor.zoom.fit` = `Fit`, `editor.zoom.fullScreen` = `Full screen` (F). The wheel and a pinch zoom as in v1. Nothing sits at the bottom right of a picture.
- The status of each element is drawn on the picture: approved; proposed, lighter; no data, hollow; error, with its reason in the inspector. A selected card, node or state takes the selection border, 2 px `--accent`. No halo, glow or ring.
- A picture shows only what the server holds (P3, P4).

```ts
type ToolbarControl =
  | { kind: 'menu'; id: string; label: MessageKey; value: MessageKey | string; items: MenuItem[] }
  | { kind: 'action'; id: string; label: MessageKey; shortcut?: string; onRun: () => void }
  | { kind: 'segmented'; id: string; label: MessageKey; options: { id: string; label: MessageKey }[]; value: string; onChange: (id: string) => void };
// each control: data-testid="toolbar-<id>"
```

### 5.3 Editor Inspector

```ts
interface InspectorTab { id: string; label: MessageKey; count?: number; content: ReactNode; headerActions?: Action[] }

interface EditorInspectorProps {
  tabs: InspectorTab[];               // one to three
  activeTab: string;
  onTabChange: (id: string) => void;
  selection: InspectorSelection;      // what the Details tab shows
}

type InspectorSelection =
  | { kind: 'item' }                                  // nothing selected: the item itself
  | { kind: 'element'; id: string; elementType: string }
  | { kind: 'several'; ids: string[] };
```

- With nothing selected, the first tab shows the item: its property list and what it holds (for an ontology, its domain products). It is never empty.
- With an element selected: a title block (kind and name, the status badge, the ⋯ menu of the element at the right), the property list, then the sections of the element, every one open. A person can fold a section with its heading (a `button` with `aria-expanded`); the inspector remembers it per section kind in the browser (`ontaix.inspector.folded`). The name and the status stay at the top while the rest scrolls.
- A section that holds elements has a `+` in its heading (`editor.section.add` = `Add {element}`); the form opens in place; a click on a row opens the same form on it. Every form ends with Propose, or Approve when the author is an Owner of what it touches and the four-eyes policy does not ask for another person (D-088); one line under the button says why: `editor.ownApproval` = `You own this domain product, so your proposal is approved at once.`
- A section whose server side is not delivered in the wave is absent, not empty (US-020).
- `data-testid`: `inspector-tab-<id>`, `inspector-section-<id>`, `inspector-menu`.

### 5.4 Proposal Bar

The teach bar of v1, carried with its behaviour and its markup (`docs/v1/ui-contract.md`, "Teach bar"), renamed: one 42 px pill at the bottom centre of the picture, 30 px from its bottom, at most 600 px wide.

```ts
type BarState =
  | { kind: 'idle' }
  | { kind: 'listening' }
  | { kind: 'processing'; queued: number }
  | { kind: 'not-understood'; reason: MessageKey }
  | { kind: 'disabled'; reason: 'live-capture-off' };

interface ProposalBarProps {
  hint: MessageKey;                    // names the item: model.bar.hint
  itemName: string;
  voice: 'available' | 'disabled-by-organization' | 'unsupported';
  state: BarState;
  onPropose: (text: string) => void;
  history: Caption[];                  // the last five captions, for the disclosure
}
```

| Key | Text |
|---|---|
| `model.bar.hint` | Describe a change to this model |
| `data.sourceBar.hint` | Describe a change to this data source |
| `data.datasetBar.hint` | Describe a change to this dataset |
| `editor.bar.propose` | Propose |
| `editor.bar.speak` | Speak |
| `editor.bar.speakTitle` | Speak: press again to stop and propose |
| `editor.bar.stopTitle` | Stop listening and propose what was heard |
| `editor.bar.listening` | Listening |
| `editor.bar.processing` | Processing |
| `editor.bar.processingQueued` | Processing · {count} queued |
| `editor.bar.notUnderstood` | Not understood |
| `editor.bar.disabled` | Live capture is disabled |
| `editor.bar.history` | Recent |
| `editor.bar.hide` | Hide |
| `editor.bar.budgetExhausted` | The monthly language model budget is spent. Ask an administrator to raise it. |
| `editor.bar.rateLimited` | The language model is busy. Try again in a moment. |
| `editor.bar.modelUnavailable` | The language model is unavailable right now. Your sentence is kept, send it again. |
| `editor.bar.draftExpired` | This draft has expired. Send the sentence again. |
| `editor.bar.draftInvalid` | This draft cannot be proposed. Send the sentence again. |
| `editor.bar.draftChanged` | This draft no longer matches its sentence. Send the sentence again. |
| `editor.bar.draftUsed` | This draft is already proposed. |

- A draft the API refuses on Propose is answered in the bar's caption, as Not understood is, and the sentence stays in the field so that Propose sends it again as a new draft (decision 84): `422 draft_ref_expired` (the draft is older than seven days) reads `editor.bar.draftExpired`; `422 draft_ref_invalid` reads `editor.bar.draftInvalid`; `422 draft_sentence_mismatch` reads `editor.bar.draftChanged`; `409 draft_ref_used` reads `editor.bar.draftUsed` with `common.open` = `Open`, which opens Changes, where the proposal already waits, and the field is cleared.

- Focus: the field draws no ring of its own inside the pill (it carries `data-focus-ring="none"`, design system section 8); while the field has the focus, the pill itself shows the global ring — `2.5px solid var(--link)`, 2 px offset, following the pill's round corners — through `:focus-within`, so the focus is seen on the whole bar and the ring is never cut by the pill's edge. The microphone, Propose and Recent keep the global ring of their own buttons (US-001, WCAG 2.4.7; decision 91).
- The microphone is shown only while voice is `available`; with `disabled-by-organization` or `unsupported` it is absent.
- What the bar produces is a draft: on the model, proposals in Changes, lighter on the canvas (D-111); in another editor, a draft on the picture, lighter, and in the inspector under `editor.draft.label` = `Drafted by AI`, with `editor.draft.accept` = `Accept` and `editor.draft.discard` = `Discard`. Nothing is saved before Accept (US-158).
- The bar exists in an editor only where the API drafts changes for that type; elsewhere it is absent, not disabled.
- `data-testid`: `proposal-bar`, `proposal-bar-input`, `proposal-bar-submit`, `proposal-bar-mic`, `proposal-bar-history`. The ids of v1 (`#say`, `#teach`, `#mic`, `#teachMore`, `#teachLog`) are kept as aliases for the suites of v1 while they run.

### 5.5 List View

The same content and the same actions as the picture, as tables, usable with the keyboard alone and by a screen reader (UX specification section 11). It replaces the picture in the work area; the inspector and the bar stay. A row opens the same inspector as a click on the picture. Built from the Data Table.

| Item | Tables of the list view |
|---|---|
| Ontology | Concepts: Name, Domain product, Status, Properties, Relationships, Data (from wave 1), Modified; Relationships: From, Relationship, To, Status, Modified |
| Data source | Tables: Schema, Table, Rows, Columns, Restricted, Freshness |
| Dataset | Columns: Table, Column, Type, Property, Restricted |

`data-testid`: `list-<table>`, for example `list-concepts`.

### 5.6 Draft Review

Where an editor holds a draft from the bar: a block at the top of the inspector, on `--info-bg` with an `--info-border`, titled `editor.draft.label` = `Drafted by AI`, then the elements concerned with their before and after, then Accept (primary) and Discard. The draft is drawn lighter on the picture. `data-testid="draft-review"`.

## 6. Command Menu

Opened by Ctrl or Cmd + K, or by the search field of the header (UX specification section 4.4). A dialog (`role="dialog"`, named `command.label` = `Command menu`), 640 px wide, 64 px from the top, full screen below 900 px, holding a combobox (`role="combobox"`, `aria-controls` the list) and a `listbox` of groups.

- Field placeholder, one key per wave: in wave 0 `command.placeholderPages` = `Search pages and actions`, since a typed search finds pages and actions only; from wave 1, with Items (US-151) and Model (US-023), `command.placeholder` = `Search items, concepts and pages`. At its right, the key `Esc`.
- With nothing typed: `command.group.recent` = `Recent` (W1, US-151: it needs the record of what the person opened, which the API keeps from wave 1), the last eight items and pages the person opened, newest first; then `command.group.actions` = `Actions`, the actions the person may run on the current page, each with its shortcut. In wave 0, Actions only.
- With text typed, up to four groups, each with eight results at most, in this order: `command.group.items` = `Items` (W1, US-151: every item of every workspace the person can enter), `command.group.elements` = `Model` (W1, US-023: concepts, relationships and domain products by name, other name or definition), `command.group.pages` = `Pages` (W0: the pages of the areas the person may open, matched in the browser), `command.group.actions` = `Actions` (W0). In wave 0 a typed search finds pages and actions only.
- A result row: the type icon, the name, its type in `--text-3`, and at the right where it is: the workspace and the folder for an item (`Operations › Procurement`), the ontology and the domain product for an element, the area for a page. Business users never see a workspace in a row.
- Matching is on the start of words, case and accents ignored; the typed letters are in weight 600. The search runs on the API from two characters, after 150 ms without typing; pages and actions are matched in the browser.
- Down and Up move, Enter opens or runs, Escape closes and gives the focus back. The highlighted row has `aria-selected="true"`.
- No result: `command.empty` = `Nothing matches "{query}"`. Loading: the groups show three grey rows. Error: `command.error` = `Search is unavailable. Pages and actions still work.` with the pages and actions that match.
- Actions offered, by page, from the wave of their page: Go to any page of the person's areas; New workspace (Administrator, wave 1); New ontology, New data source, New dataset (in a workspace); Import, Export, Arrange, Full screen, Fold inspector (Model).
- `data-testid`: `command-menu`, `command-input`, `command-group-<id>`, `command-result` (with `data-row-id`).

## 7. States

Each page has the states of UX specification section 6.1. The common texts are below; each page in sections 8 to 12 adds its own empty text and any state of its own. A message to the person is a short sentence; the title of a state is a noun phrase with no end punctuation.

| State | Look | Key = text |
|---|---|---|
| Empty, first use | Centred in the work area, 96 px from the top: a title (16 px, weight 600), one sentence (14 px, `--text-2`), the one action that starts it. No illustration, no sample. | Per page: `<page>.empty.title`, `<page>.empty.sentence`, `<page>.empty.action` |
| Empty, filtered | The same place, in a table: a title, and the action. | `state.filtered.title` = `Nothing matches these filters`; `state.filtered.clear` = `Clear filters` |
| Loading | The skeleton of the real layout within 100 ms: grey blocks (`--surface-2`) where text, rows and cards will be, no spinner on the page. The page root has `aria-busy="true"` and a live region says `state.loading` = `Loading {page}`. | — |
| Partial | What loaded, and above the part that did not, a line on `--danger-soft`: what did not load, and Retry. | `state.partial.line` = `{part} did not load.`; `state.retry` = `Retry` |
| Error | Centred: what failed, what was not changed, the next step, the reference; Try again and Contact support. | `state.error.title` = `This page did not load`; `state.error.sentence` = `Nothing was changed. Try again, or give this reference to support.`; what failed, the `failed` message of section 4.1, under the title: `state.failed` = `{page} did not load.` with the page's title, or on the frame's error page `state.failed.person` (section 8.2); with no reference from the API, `state.error.sentenceNoReference` = `Nothing was changed. Try again.` and no reference line; `state.error.reference` = `Reference {reference}`; `state.error.tryAgain` = `Try again`; `state.error.contactSupport` = `Contact support` (from wave 7, with Help) |
| No permission | Centred: what the page is (its type and name), who can grant access, and a way back. Never a blank page or a raw 403. | `state.noPermission.title` = `No access`; `state.noPermission.grantedBy` = `{who} can give you access.`; `state.back` = `Back` |
| No data behind it | In place of the figure, the list or the record: the fact and, for a person who may bind, the action. | `state.noData.title` = `No data behind it`; `state.noData.bind` = `Bind data`; `state.noData.askOwner` = `The owners of {domainProduct} can bind it.` |
| Unavailable | A line on `--danger-soft` at the top of the content: what is down, when it was last reached, and what still works. | `state.unavailable.dataSource` = `{name} cannot be reached. Last reached {date}.`; `state.unavailable.engine` = `The query engine is unavailable. The model and its proposals still work.`; `state.unavailable.languageModel` = `The language model is unavailable. Proposals by hand still work.`; `state.unavailable.never` = `{name} has not been reached yet.` |

The "who" of No permission is computed by the API: `state.noPermission.workspaceAdmins` = `Administrators of {workspace}`; `state.noPermission.owners` = `Owners of {domainProduct}`; `state.noPermission.admins` = `Administrators of the organization`. Request access, with a reason, joins the No permission state in wave 3 (C-04).

A figure that has no data behind it — the records of a concept without a binding, the share filled of an unbound property, a coverage — reads `state.noData.title` = `No data behind it`, never `0` and never `—` (US-034, S6). `0` is shown only for a binding that holds no row, `—` only for a value that is empty in data that exists.

A list whose rows are fewer than its total because of the person's scope says nothing about the rows it does not show: no count, no lock, no empty column (UX specification section 6).

## 8. Account, Home And Inbox

How a page is given below: its address, its wave and stories, who opens it; its page header; its content; its inspector; its states where they differ from section 7; its selectors. Every text is `key` = `Text`.

### 8.1 Sign-In Pages (C-01, C-02, C-03, C-06)

The sign-in pages sit outside the shell: one card, 400 px wide, centred on `--bg`, on the house radius, with the wordmark and the tagline at its top (`account.tagline` = `business as a product`). No rail, no header. The links to the privacy notice and the terms of use join their foot in wave 7.

**Sign in** — `/sign-in`; W0, single sign-on and Forgot password W1; US-007, US-002.

| Element | Key = text |
|---|---|
| Title | `account.signIn.title` = `Sign in` |
| Fields | `account.field.email` = `Email`; `account.field.password` = `Password` |
| Link (W1) | `account.signIn.forgot` = `Forgot password` |
| Primary | `account.signIn.submit` = `Sign in` |
| Divider and button (W1, shown when the deployment has an organization with single sign-on) | `account.signIn.or` = `or`; `account.signIn.sso` = `Sign in with single sign-on`. It reads the domain of the email typed and goes to the provider of that organization; with no email it shows beside Email `account.signIn.ssoNeedsEmail` = `Enter your email first.` |
| Refusal | The `detail` of the Problem, in `--danger` under the title; the password is cleared and focused (v1). |
| No organization | `account.signIn.noOrganization` = `Your account belongs to no organization. Ask your administrator.` |
| Network or server error | `account.signIn.unavailable` = `Sign-in is unavailable. Try again in a moment.` |
| Session ended | `account.signIn.sessionEnded` = `Your session ended. Sign in again.` |

**Choose a new password** (forced change, and the page a reset link opens, `/sign-in/reset/:token`) — W0, reset W1: title `account.newPassword.title` = `Choose a new password`; fields `account.field.newPassword` = `New password` with the helper `account.newPassword.rule` = `At least {count} characters` (the count from the API), `account.field.confirmPassword` = `Confirm password`; primary `account.newPassword.submit` = `Save password`. Mismatch: `account.newPassword.mismatch` = `The two passwords differ.` An expired or used link: `account.reset.expired` = `This link has expired or was already used.` with `account.reset.again` = `Send a new link`.

**Forgot password** — `/sign-in/forgot-password`; W1; US-002: title `account.forgot.title` = `Reset password`; field Email; primary `account.forgot.submit` = `Send link`; link `account.forgot.back` = `Back to sign in`. After the send, the same text whatever the address: `account.forgot.sent` = `If {email} has an account, a link is on its way. It works once, for one hour.`

**Two-step verification** — `/sign-in/two-step`; W1; US-003.

| Step | Content |
|---|---|
| Setup | Title `account.twoStep.setupTitle` = `Set up two-step verification`; the QR code (`img` named `account.twoStep.qr` = `QR code for your authenticator app`); `account.twoStep.setupKey` = `Setup key` with the key in `--font-mono`, grouped by four; field `account.twoStep.code` = `Code`; primary `account.twoStep.verify` = `Verify`. |
| Recovery codes | Title `account.twoStep.recoveryTitle` = `Recovery codes`; the ten codes in `--font-mono`, two columns; `account.twoStep.copy` = `Copy codes`; primary `common.continue` = `Continue`. Shown once. |
| Code | Title `account.twoStep.title` = `Two-step verification`; field Code; primary Verify; link `account.twoStep.useRecovery` = `Use a recovery code`. |
| Recovery code | Field `account.twoStep.recoveryCode` = `Recovery code`; primary Verify; link `account.twoStep.useApp` = `Use a code from your app`. |
| Wrong code | Beside the field: `account.twoStep.wrong` = `This code is not valid. Try the next one.` |

**Choose organization** — `/sign-in/organization`; W0 (carried from v1); US-007. Title `account.organization.title` = `Choose organization`. One button per organization of the session, sorted by name, each with its name (`data-org` = the organization's identifier, as in v1). Footer: `account.signOut` = `Sign out`. Behaviour, keys and refusals as in v1 (`docs/v1/ui-contract.md`, "Memberships in several organizations"); the note of v1 under the list is not carried.

**Invitation** — `/invitation/:token`; W1; US-004. Title `account.invitation.title` = `Accept invitation`; under it the organization's name; fields New password (with its rule) and Confirm password; primary `account.invitation.submit` = `Create account`; where the organization has single sign-on, the divider `or` and `Sign in with single sign-on`; at the foot `account.invitation.validUntil` = `Valid until {date}`. Expired: `account.invitation.expired` = `This invitation has expired. Ask {name} for a new one.` Used: `account.invitation.used` = `This invitation was already used.` with Sign in.

Selectors: each sign-in page root has `data-page` (`C-01`, `C-02`, `C-03`, `C-06`); fields are found by their label.

### 8.2 No Access, Not Found, Error (C-04)

W0; US-001. Shown in place of the page, inside the shell, with the rail and the header; no panel and no inspector. Centred, 96 px from the top.

| Page | Content |
|---|---|
| No access | Title `state.noPermission.title` = `No access`; a card with the type icon, the name and the type of what the page is (when the API may say it); `state.noPermission.grantedBy` = `{who} can give you access.`; `state.back` = `Back`. Request access, with a reason, joins in wave 3. |
| No area | For a person whose roles open no area of the wave: title `No access`; `state.noArea` = `Your roles open no area of Ontaix. An administrator of {organization} can give you a role.`; `account.signOut` = `Sign out`. |
| Not found | Title `state.notFound.title` = `Page not found`; `state.notFound.sentence` = `This page does not exist, or what it showed was deleted.`; `state.notFound.firstArea` = `Go to {area}`, the first area of the person's rail (Home from wave 1); `Back`. |
| Error | Section 7, Error. When `GET /v2/me` fails, the frame cannot say which areas the person opens: it shows this error with the header and an empty rail — no rail item, since the areas are what failed to load — `failed` = `state.failed.person` = `Your areas did not load.`, and Try again reads `GET /v2/me` again (decision 71). |

`data-page="C-04"` with `data-state` `no-permission`, `not-found` or `error`.

### 8.3 Profile (C-05)

`/profile`; W0 password, W1 two-step verification, W3 notifications; US-007, US-003. From the account menu. No panel, no inspector, no rail item active. Page header: title `account.profile.title` = `Profile`. One column, 720 px at most, in sections, each a property list with its actions under it.

| Section | Rows | Actions |
|---|---|---|
| `account.profile.password` = `Password` | `account.profile.changed` = `Changed` — the date of the last change, or `—` | `account.profile.changePassword` = `Change password`, which opens the dialog of v1: `Current password`, `New password`, `Confirm password`, and `Save password` |
| `account.profile.twoStep` = `Two-step verification` (W1) | `account.profile.enrolledOn` = `Enrolled on` — a date, or `account.profile.notEnrolled` = `Not enrolled`; `account.profile.codesLeft` = `Recovery codes left` | Not enrolled: `account.profile.setUp` = `Set up`. Enrolled: `account.profile.replaceDevice` = `Replace device`; `account.profile.newCodes` = `New recovery codes` |

The profile has no setting for motion (D-172) and no language (D-131).

### 8.4 Home (H-01)

`/home`; W1; US-194, from wave 3 US-156. Everyone. One page, no panel and no inspector (UX specification section 8.28). Page header: title `home.title` = `Home`, no action.

Blocks, in this order, each a card with a title and its count in `--text-3`, a table of at most five rows, and a link to the whole list. Two columns from 1280 px — Inbox and Recent at the left (two thirds), Apps and Workspaces at the right — one column below, in the same order. A block with nothing to show is absent.

| Block | Columns | Link |
|---|---|---|
| `home.inbox` = `Inbox` | Type, Item, Requested by, Date (as G-02) | `home.openInbox` = `Open inbox` |
| `home.recent` = `Recent` | `common.column.name` = `Name` (with the type under it), `home.column.workspace` = `Workspace`, `home.column.opened` = `Opened` | — |
| `home.apps` = `Apps` (W3) | Name, Status | `home.openApps` = `Open apps` |
| `home.workspaces` = `Workspaces` (a person who builds) | Name, `home.column.items` = `Items` | `home.openWorkspaces` = `Open workspaces` |

**First steps** (FR-WSP-16; UX specification section 8.11). In an organization with no published app the block `home.firstSteps.title` = `First steps` takes the place of the other blocks. Each step is a row: its number, its label, its mark — `home.firstSteps.done` = `Done`, `home.firstSteps.next` = `Next` or `home.firstSteps.later` = `Later` — one sentence that says why, and, on the step that is Next only, its action. A step whose server side does not exist in the wave is absent. `home.firstSteps.hide` = `Hide` at the block's top right; the account menu brings it back.

| Step | Label | Why | Action (when Next) |
|---|---|---|---|
| 1 | `home.firstSteps.workspace` = `Create a workspace` | `home.firstSteps.workspaceWhy` = `A workspace holds what a team builds and owns.` | `New workspace` (Administrator); for anyone else the sentence `home.firstSteps.askAdmin` = `An administrator of the organization creates workspaces.` |
| 2 | `home.firstSteps.material` = `Add knowledge or connect a data source` (W1: `home.firstSteps.dataSource` = `Connect a data source`) | `home.firstSteps.materialWhy` = `Ontaix learns your business from what people say and from your data.` | `New knowledge` from wave 2; `New data source` in wave 1 |
| 3 | `home.firstSteps.ontology` = `Create an ontology` | `home.firstSteps.ontologyWhy` = `An ontology is the model of a part of your business.` | `New ontology` |
| 4 | `home.firstSteps.release` = `Release a domain product` | `home.firstSteps.releaseWhy` = `People and agents read only what is released.` | `home.firstSteps.openRelease` = `Open test and release` |
| 5 | `home.firstSteps.app` = `Publish an app` (W3) | `home.firstSteps.appWhy` = `An app is what business users open.` | `New app` |

States: loading, the skeleton of the blocks; a block that did not load shows the partial line in its place; nothing to show at all (no app, no workspace, nothing waiting, nothing opened) cannot happen to a builder in an organization with no app, who sees the first steps; for a Member: `home.empty.title` = `Nothing to show`, `home.empty.sentence` = `Apps published to you and what waits for you appear here.` At 360 px the blocks stack in the same order.

Selectors: `home-block-inbox`, `home-block-recent`, `home-block-apps`, `home-block-workspaces`, `home-first-steps`, each step `home-step-<n>` with `data-mark` `done`, `next` or `later`.

### 8.5 Inbox (G-02)

`/inbox`, `/inbox/:entryId`; W1, grows each wave; US-130, US-152. Everyone. No panel (UX specification section 3). Page header: title `inbox.title` = `Inbox`.

- Filter chips by type, each with its count: `inbox.chip.all` = `All`; in wave 1 `inbox.type.proposal` = `Proposals`, `inbox.type.connection` = `Connection requests`, `inbox.type.release` = `Releases`; the types of later waves join with them (questions and gaps W2, flags and suggestions W3, approvals W5).
- Table: `inbox.column.type` = `Type`, `inbox.column.item` = `Item` (the name, and under it where it belongs: the ontology and the domain product, or the workspace), `inbox.column.requestedBy` = `Requested by`, `inbox.column.date` = `Date`. Oldest first. A row the person has decided leaves the list.
- Requested by names the person who did the act (R10). For what the engine or discovery produced, it names the person who started the run.
- Inspector, for the selected entry: its kind and its name; the property list — Type, Status (`Waiting`), then what is specific (Ontology, Domain product, Workspace), Requested by, Date; for a proposal, **what changes**: the element's name and its drafted content — the definition of a concept, the action of a relationship, the type and column of a property, the table and key of a binding — under `Drafted by AI` when a model drafted it, so that the click that approves sees what it approves (D-111); the evidence block (UX specification section 6); then its actions, the approval last and gold:

| Type | Actions |
|---|---|
| Proposal | `Approve` (gold), `Reject`, `inbox.openInModel` = `Open in model` |
| Connection request | `inbox.approveConnection` = `Approve connection` (gold), `Reject`, and the line of what will be read: `inbox.connection.reads` = `{item} reads {what}` |
| Release | `inbox.openRelease` = `Open release` |

- Reject asks for a reason in a dialog: field `common.reason` = `Reason`, action `Reject`.
- Empty: `inbox.empty.title` = `Nothing waits for you`; `inbox.empty.sentence` = `Proposals, requests and releases that need you arrive here.` No action.
- The count of the rail and of Home is the number of rows of this list.

Selectors: `inbox-list` (rows with `data-row-id`), `inbox-entry`.

## 9. Workspaces

### 9.1 Workspaces (B-01)

`/workspaces`; W1 (in wave 0 the area opens on the one workspace of the organization, B-02); US-150. Builders, Owners, Administrators.

- Panel: heading `workspaces.panel.title` = `Workspaces`; one entry per workspace the person can enter, by name, with its number of items at the right.
- Page header: title `workspaces.title` = `Workspaces`; primary `workspaces.new` = `New workspace` for an Administrator of the organization.
- Table `workspaces-list`: `common.column.name` = `Name`; one column per type of item that exists in the wave, with the number of items of that type — in wave 1 `workspaces.column.dataSources` = `Data sources`, `workspaces.column.datasets` = `Datasets`, `workspaces.column.ontologies` = `Ontologies`; `common.column.modified` = `Modified`. Numbers align at the end.
- Row menu, for an Administrator of the workspace: `workspaces.rename` = `Rename…`, `workspaces.members` = `Members`, `workspaces.archive` = `Archive…`. Archive confirms: title `workspaces.archive.title` = `Archive {name}?`, body `workspaces.archive.body` = `{name} becomes read-only. Its Live content keeps serving what is connected to it.`, action `workspaces.archive.confirm` = `Archive`. An archived workspace shows the status `Retired` beside its name.
- Rename is a dialog with one field, `common.field.name` = `Name`, and `common.save` = `Save`.
- Empty: `workspaces.empty.title` = `No workspaces`; `workspaces.empty.sentence` = `A workspace is where a team builds and owns its items.`; action `New workspace`, or for anyone else `workspaces.empty.askAdmin` = `An administrator of the organization creates workspaces.`
- No inspector.

### 9.2 New Workspace (B-05)

W1; US-150. A dialog, opened by New workspace (B-01, Home, the command menu): title `workspaces.newDialog.title` = `New workspace`; fields Name (required) and `common.field.description` = `Description`; `Cancel` and `workspaces.newDialog.create` = `Create workspace`. On success the workspace opens (B-02) and a toast says `workspaces.created` = `Workspace {name} created`. A name in use: `workspaces.nameTaken` = `A workspace named {name} exists. Choose another name.` The creator becomes its Administrator and Builder, through the two groups the product creates.

### 9.3 Workspace And Folder (B-02)

`/workspaces/:workspaceId`, `/workspaces/:workspaceId/folders/:folderId`; W0 with ontologies, folders W1, other types with their waves; US-025, US-151, US-155, US-157, US-159.

- Panel: as B-01. The panel does not list the folders and items of the workspace, as UX specification section 4 says it does; the breadcrumb and the table do (decision 51: a workspace holds more items than the nine entries a panel may show, and the pictures S05 and N06 list the workspaces).
- Page header: breadcrumb `Workspaces` (in a folder: `Workspaces › {workspace} › {folders}`); title the workspace's name (in a folder, the folder's name). Primary `workspaces.workspace.new` = `New`. Secondary, for an Administrator of the workspace, on the workspace only (not on a folder): `workspaces.workspace.members` = `Members` (W1) and `workspaces.workspace.recycleBin` = `Recycle bin` (W1).
- **New** opens a menu (`workspace-new-menu`): groups with a heading, each type by its name and icon only, in this order: `workspaces.family.data` = `Data` — `workspaces.type.dataSource` = `Data source`, `workspaces.type.dataset` = `Dataset` (W1); `workspaces.family.meaning` = `Meaning` — `workspaces.type.knowledge` = `Knowledge` (W2), `workspaces.type.ontology` = `Ontology` (W0); `workspaces.family.work` = `Work` (W4); `workspaces.family.use` = `Use` (W3); a divider; `workspaces.type.folder` = `Folder` and `workspaces.importDefinition` = `Import definition` (W1). A group with no type in the wave is absent. A type opens its creation page in the folder that is open.
- Toolbar, above the table (W1): the switch `workspaces.view.byFolder` = `By folder` · `workspaces.view.everything` = `Everything` (`role="radiogroup"`); filter chips by type, each with its count (`All {count}`, `Ontologies {count}`…); a search field `workspaces.search` = `Find in {workspace}`. Filters and search look in the whole workspace; in By folder with a filter or a search the table lists matches from every folder with the Folder column.
- Table `workspace-items`. Columns: `Name`; `workspaces.column.folder` = `Folder` (in Everything, and in By folder while filtered); `common.column.type` = `Type`; `common.column.status` = `Status`; `common.column.owner` = `Owner` (W1); `workspaces.column.connectedTo` = `Connected to` (W1); `workspaces.column.usedBy` = `Used by` (W1); `Modified` (the item's `updatedAt`). In wave 0: Name, Type, Status, Modified. Owner is absent until wave 1, when the API serves the owner groups (FR-WSP-15): it is not filled with the creator, who is not the owner, nor with `—`, which would say the owner is empty (decision 77). Folders come first, sorted by name, their Type cell reading `workspaces.folderType.one` = `Folder · 1 item`, `.other` = `Folder · {count} items`. Connected to and Used by hold the names of the items, comma separated, cut with `+{count}` after two.
- Status of an item: an ontology is `Draft` until one of its domain products is Live, then `Live`, or `At risk` when one of its Live elements is at risk; a data source is `Live`, `Paused` or `At risk` (unreachable, or a check failed); a dataset is `Live` or `At risk`.
- Owner names the owner group: the Owners of the domain products for an ontology, the Administrators of the workspace for a data source and a dataset.
- Row menu (W1), in this order: `common.open` = `Open`; `common.rename` = `Rename…`; `workspaces.moveTo` = `Move to…`; `workspaces.settings` = `Settings`; `workspaces.exportDefinition` = `Export definition`; a divider; `common.delete` = `Delete…`. For a folder: Open, Rename…, Move to…, Delete…. In wave 0 the row menu of an ontology holds `common.open` = `Open` and `common.delete` = `Delete…` only: the "Remove" of a company in v1, kept as a proposal — the inspector shows its impact in place (section 9.10: its concepts, relationships and domain products, and the open proposals rejected with it), then `Propose`; it is removed once an Owner approves it.
- From wave 1, Delete moves an item to the recycle bin after its impact (section 9.10). Refusals stay on the page as a line under the header, not as a toast: `workspaces.delete.folderNotEmpty` = `{folder} holds {count} items. Move or delete them first.`; `workspaces.delete.connected` = `{item} cannot be deleted while {count} items are connected to it.` followed by their names, each a link.
- Inspector: with nothing selected, the workspace — Type `Workspace`, `common.field.description` = `Description`, `workspaces.property.items` = `Items`, `common.field.created` = `Created` (W0, its `createdAt`), `common.field.createdBy` = `Created by` (W1, its `createdBy`); a workspace serves no date or author of change, so it shows no Modified and no Modified by (decision 77). With an item selected: the title block (type, name, status); its property list — Type, Status, Owner (W1), then for an ontology `workspaces.property.domainProducts` = `Domain products` and `workspaces.property.concepts` = `Concepts`, for a data source `workspaces.property.system` = `System` and `workspaces.property.datasets` = `Datasets`, for a dataset `workspaces.property.dataSource` = `Data source` and `workspaces.property.tables` = `Tables`; then Modified (W0, the item's `updatedAt`) and Modified by (W1, its `updatedBy`); the sections `Connected to` and `Used by` (W1), each row a link; the action `Open`. With a folder selected: Type `Folder`, Items, Modified, Modified by, and Open.
- Empty workspace: `workspaces.workspace.empty.title` = `No items`; `workspaces.workspace.empty.sentence` = `A workspace holds the items a team builds and owns.`; one card per natural first item that exists in the wave, each a button with the type's icon and name only — W0 Ontology; W1 Data source, Ontology; from W2 Data source, Knowledge, Ontology.
- Empty folder: `workspaces.folder.empty.title` = `Empty folder`; `workspaces.folder.empty.sentence` = `What you create here stays in this folder.`; action `New`.
- No permission: the person is not a member of the workspace: who can grant it is `Administrators of {workspace}`.

Selectors: `workspace-new`, `workspace-new-menu` (items with `data-action` `new-<type>`), `workspace-view-switch`, `workspace-filters`, `workspace-search`, `workspace-items`.

### 9.4 New Folder (B-03) And Move To (B-04)

W1; US-155.

- **New folder** is a dialog: title `workspaces.newFolder.title` = `New folder`; fields `Name` and `workspaces.create.location` = `Location` (the workspace and folder it goes in, read-only, with `workspaces.create.change` = `Change`, which opens Move to in its choose mode as a popover inside the dialog); `Cancel` and `workspaces.newFolder.create` = `Create folder`. A sixth level is refused beside the field: `workspaces.newFolder.tooDeep` = `Folders go five levels deep at most.`
- **Move to** is a popover anchored to the row: heading `workspaces.moveTo.title` = `Move {name} to`; the workspace and its folders as a tree (`role="tree"`), the current place disabled; `Cancel` and `workspaces.moveTo.confirm` = `Move here`. A toast confirms: `workspaces.moved` = `{name} moved to {folder}` with `Undo`. Nothing about connections, access or releases changes.

Selectors: `move-to` (items `role="treeitem"` with `data-row-id`).

### 9.5 Members (B-06)

`/workspaces/:workspaceId/members`; W1; US-150. Members of the workspace read it; its Administrators change it.

- Page header: breadcrumb `Workspaces › {workspace}`; title `workspaces.members.title` = `Members`; primary `workspaces.members.add` = `Add people` (Administrator of the workspace).
- Two sections, `workspaces.members.administrators` = `Administrators {count}` and `workspaces.members.builders` = `Builders {count}`, each a table: Name, `workspaces.members.addedBy` = `Added by`, `workspaces.members.addedOn` = `Added on`; row menu `workspaces.members.remove` = `Remove…`.
- Add people is a dialog: `workspaces.members.people` = `People` (search by name or email, several), `workspaces.members.group` = `Group` (Administrators or Builders); `Cancel` and `Add people`.
- Remove confirms: `workspaces.members.removeTitle` = `Remove {name} from {group}?`; `workspaces.members.removeBody` = `{name} loses this role at the next request.`; `workspaces.members.removeConfirm` = `Remove`. The last administrator cannot be removed: `workspaces.members.lastAdmin` = `A workspace keeps at least one administrator.`
- A group with nobody in it shows one line in place of its table: `workspaces.members.noBuilders.title` = `No builders`; `workspaces.members.noBuilders.sentence` = `Add people to let them build in {workspace}.` (Administrators is never empty.)
- No permission: a person who is not a member of the workspace sees No access, with `Administrators of {workspace}` as who can grant it.

### 9.6 Connections Of An Item (B-19 And Every Editor)

`…/items/:itemId/connections`; W1; US-152. The last but one section of every editor, the same for every type (UX specification section 4.1).

- Page header: breadcrumb `{workspace} › {item}`; title `workspaces.connections.title` = `Connections`; the item's status badge; primary `workspaces.connections.connect` = `Connect`.
- Three sections, each a table: `workspaces.connections.connectedTo` = `Connected to {count}` and `workspaces.connections.usedBy` = `Used by {count}` — columns Item (with its type under it), `workspaces.column.workspace` = `Workspace`, Status (`Approved`, `Waiting`, `Rejected`), `workspaces.connections.approvedBy` = `Approved by`, `workspaces.connections.approvedOn` = `Approved on`; `workspaces.connections.requests` = `Requests {count}` — columns Item, Workspace, `Requested by`, `workspaces.connections.requestedOn` = `Requested on`, and for the owner `Approve connection` and `Reject`. An empty section shows one line: `workspaces.connections.none` = `No connections` or `workspaces.connections.noRequests` = `No requests`.
- Row menu: `Open`, `workspaces.connections.remove` = `Remove…`, which shows its impact first (section 9.10).
- **Connect** is a dialog: `workspaces.connections.item` = `Item` (the items of the types this item may connect to, in every workspace the person can read, with their workspace); the line of who approves; `Cancel` and `workspaces.connections.connect` = `Connect` when no approval is needed, or `workspaces.connections.request` = `Request connection` when an Administrator of the other workspace approves. The line: `workspaces.connections.approvedBy.line` = `Administrators of {workspace} approve this connection.`
- Nothing is copied by a connection; a connection across workspaces shows the other workspace in its row.

### 9.7 Settings Of An Item (B-60)

`…/items/:itemId/settings`; W1; US-151, US-157, US-039. The last section of every editor, the same for every type. A form (R16): sections, labelled fields, `common.saveChanges` = `Save changes` and `common.discard` = `Discard`, both disabled until a field changes.

| Section | Content |
|---|---|
| `workspaces.settings.general` = `General` | Name, Description |
| `workspaces.settings.access` = `Access` | Who can work on the item: a table Group, `common.column.role` = `Role`, `workspaces.settings.scope` = `Scope`, read-only. For an Administrator of the organization, `workspaces.settings.openRoles` = `Open roles and scopes` (G-16). |
| `workspaces.settings.archive` = `Archive` | `workspaces.settings.archiveAction` = `Archive {type}`, with a confirmation: `Archive {name}?`, body `{name} becomes read-only. Its Live content keeps serving what is connected to it.` |
| `workspaces.settings.empty` = `Empty model` (ontology only) | `workspaces.settings.emptyAction` = `Empty model` opens, in place in this section, its impact as a block: the line `workspaces.settings.emptyBody` = `{concepts} concepts and {relationships} relationships leave the model, and {proposals} open proposals are rejected. Nothing changes until an owner approves it.`, then `common.propose` = `Propose` and `Cancel` |
| `workspaces.settings.delete` = `Delete` | `workspaces.settings.deleteAction` = `Delete {type}` (red) opens, in place in this section, the impact table (section 9.10), then `Delete` (red) and `Cancel`; the item goes to the recycle bin. While items are connected to it, the button is disabled and the line `{item} cannot be deleted while {count} items are connected to it.` names them, each a link. |

### 9.8 Recycle Bin (B-07)

`/workspaces/:workspaceId/recycle-bin`; W1; US-157. Administrators of the workspace only; anyone else sees No access.

- Page header: breadcrumb `Workspaces › {workspace}`; title `workspaces.bin.title` = `Recycle bin`.
- Table `recycle-bin`: Name, Type, Folder, `workspaces.bin.deletedBy` = `Deleted by`, `workspaces.bin.deletedOn` = `Deleted on`, `workspaces.bin.purgedOn` = `Purged on` (a date, no time); at the end of the row `workspaces.bin.restore` = `Restore` and the ⋯ with `workspaces.bin.deleteForGood` = `Delete for good…`.
- Restore: toast `workspaces.bin.restored` = `{name} restored to {folder}`, or `workspaces.bin.restoredTop` = `{name} restored to the top of {workspace}` when its folder is gone.
- Delete for good: title `workspaces.bin.deleteTitle` = `Delete {name} for good?`; body `workspaces.bin.deleteBody` = `This cannot be undone.`; field `workspaces.bin.typeName` = `Type {name} to confirm`; action `Delete for good` (red), enabled once the name is typed exactly.
- Empty: `workspaces.bin.empty.title` = `No deleted items`; `workspaces.bin.empty.sentence` = `A deleted item waits here for {days} days, then it is purged.`

### 9.9 New Ontology (B-09)

`/workspaces/:workspaceId/new/ontology`; W0 name, description, first domain product and Empty or Ontology file; W1 owners and Dataset; Knowledge from wave 2; target questions W3; US-025, US-151, US-201.

- A full page, not a dialog. Page header: breadcrumb `{workspace} › New`; title `workspaces.newOntology.title` = `New ontology`.
- The form, 720 px at most: `Location` with Change (section 4.9); `Name` (required); `Description`; `workspaces.newOntology.firstDomainProduct` = `First domain product` (W0, required, `firstDomainProduct.name` of L-051), its helper `workspaces.newOntology.firstDomainProductHelp` = `Every concept belongs to a domain product. More can be added in the Model.`, marked `Required` (section 4.10); left empty, the error beside it reads `workspaces.newOntology.firstDomainProductMissing` = `Enter a name for the first domain product.` (decision 79); from W1, beside it, `workspaces.newOntology.owners` = `Owners` (groups or people; the person by default); `workspaces.newOntology.startFrom` = `Start from`, a radio group of cards with a label only: `workspaces.start.empty` = `Empty`, `workspaces.start.knowledge` = `Knowledge` (W2), `workspaces.start.dataset` = `Dataset` (W1), `workspaces.start.file` = `Ontology file`.
- Ontology file: a file field `workspaces.newOntology.file` = `File`, its helper the formats the API reads, as v1 names them (`Turtle, RDF/XML, JSON-LD, OWL/XML, N-Triples, OBO, CSV, XLSX`).
- Dataset: the datasets of the workspace as a checklist, each with its name and `workspaces.newOntology.tables.one` = `1 table`, `.other` = `{count} tables`. At least one is required. With no dataset in the workspace, in place of the checklist: `workspaces.newOntology.noDataset` = `This workspace has no dataset.` and the action `workspaces.newOntology.newDataSource` = `New data source` (its Scope step creates the first dataset); the choice Dataset stays, and Create ontology is disabled while it is chosen.
- Actions at the foot: `Cancel` and `workspaces.newOntology.create` = `Create ontology`.
- After Create: an empty start opens the Model (B-10); a file opens Import (B-08) at the Mapping step (W1) or puts its proposals in Changes (W0); a dataset opens the Model with the Discovery run under way (B-12).
- A name in use in the workspace: `workspaces.newOntology.nameTaken` = `An ontology named {name} exists in {workspace}.`
- A First domain product name that another domain product of the organization holds, case ignored (`409 duplicate_label`), is an error beside that field: `workspaces.newOntology.firstDomainProductTaken` = `A domain product named {name} exists in the organization.` (decision 83).
- Entered values stay if the person leaves and comes back (section 4.9).

### 9.10 Impact And Deletion

Before a rename, a delete, the removal of a connection or of a table, the product shows the impact (FR-MOD-11, US-200, US-181). Never in a dialog (`AGENTS.md` section 3): the impact opens in place, as a block where the person acted — in the inspector for an element of the model or an item selected in a workspace, in the Settings section for the item itself, above the list for a connection or a table of a dataset (section 4.12). The block holds:

- Its heading: `common.impact.renameTitle` = `Rename {name}`, `common.impact.deleteTitle` = `Delete {name}`, `common.impact.removeTitle` = `Remove {name}`.
- For a rename, the field `New name` first.
- The table `common.impact.title` = `Impact`: `common.impact.item` = `Item`, `common.column.type` = `Type`, `common.impact.use` = `Use`. With nothing affected: `common.impact.none` = `Nothing uses {name}.`
- `common.impact.approval` = `Approval` (W1): one row per role that approves — `Owner` with the owner group, and `Governor` when one is required. In wave 0 there are no owner groups (FR-WSP-15, W1) and the block has no Approval part: no row is filled with a name the server does not give (`Owners of {ontology}` is not used). Once proposed, the card in Changes names who approves, from `decision.approvers` (section 10.1) (decision 83).
- Its action: `Propose` when the change is a proposal, or its effect (`Delete`, `Remove`) in red when it is not; and `Cancel`, which closes the block.

An action that cannot be undone, after the block, asks a confirmation that states counts only: `common.impact.confirm.one` = `1 item uses {name}.`, `.other` = `{count} items use {name}.`

### 9.11 Import Definition (B-62)

W1; US-159. From New › Import definition. A dialog: title `workspaces.import.title` = `Import definition`; `workspaces.import.file` = `File` (a JSON definition), then what it holds as counts by type, one line: `workspaces.import.holds` = `Holds {counts}`, where counts reads `1 ontology, 2 datasets` (each type with its plural form); `Location` with Change; `Cancel` and `workspaces.import.confirm` = `Import`. The items arrive as `Draft`; a toast says `workspaces.import.done.one` = `1 item imported as a draft`, `.other` = `{count} items imported as drafts`, with `Open`. A refusal stays in the dialog, beside the file: `workspaces.import.schemaMismatch` = `This file does not match the schema of a {type} definition: {reason}`; `workspaces.import.unknownVersion` = `This file uses schema version {version}, which this product does not read.`

Export definition, in the ⋯ of an item and of a domain product (W1), downloads the file and says `workspaces.export.done` = `Exported {file}`.

## 10. The Ontology Editor

The editor of an ontology: panel entries, in this order and from their wave: `model.section.model` = `Model` (W0), `model.section.data` = `Data` (W1), `Conformance` (W2, with its count of open gaps), `Business logic` (W2), `model.section.testAndRelease` = `Test and release` (W1), `Connections` (W1), `Settings` (W1). In wave 0 the panel holds Model only.

### 10.1 Model (B-10)

`…/items/:itemId/model`; W0, the "+" of the canvas, the list view and the changes by hand with their impact W1; US-010, US-020, US-021, US-022, US-025, US-200, US-023, US-034.

**Page header.** Breadcrumb `{workspace} › {folders} › {ontology}`; title `model.title` = `Model`; the status badge of the ontology; secondary `model.import` = `Import` (I) and `model.export` = `Export`. No primary action: the bar proposes.

**Canvas toolbar** (`toolbar-*`), left to right:

| Control | Label and value | Content | Wave |
|---|---|---|---|
| `ontologies` | `model.toolbar.ontologies` = `Ontologies`, value `model.toolbar.ontologiesShown` = `{count} shown` | A menu of the ontologies the person can read, each with a check; the open one is checked and cannot be unchecked. Several ontologies are drawn with their hulls (UX specification section 2.1). | W0 |
| `show` | `model.toolbar.show` = `Show`, value the choice | A menu: `model.show.none` = `None`, `model.show.coverage` = `Data coverage` (W1); `States` (W2), the processes (W4), the agents (W4). One choice at a time, except the processes. | W1 (a menu with one choice is absent in W0) |
| `domains` | `model.toolbar.domains` = `Domains`, value `model.toolbar.domainsAll` = `All`, the name of the one shown, or `model.toolbar.domainsSome` = `{count} of {total}` | A menu: each domain product with its colour dot and a check (drawn or not), `model.toolbar.domainsShowAll` = `Show all`; a click on a name focuses that domain product, as the domains card of v1 did. Key D. | W0 |
| `selection` | While two concepts or more are selected: `model.toolbar.selected` = `{count} selected`, `model.toolbar.deleteSelected` = `Delete selected`, `model.toolbar.clearSelection` = `Clear selection` | As the selection bar of v1. | W0 |
| `arrange` | `model.toolbar.arrange` = `Arrange` (A) | As v1. | W0 |
| `zoom` | The zoom as a percentage, `100%` | A menu: `editor.zoom.in` = `Zoom in`, `editor.zoom.out` = `Zoom out`, `editor.zoom.reset` = `Actual size`, `editor.zoom.fit` = `Fit`, `editor.zoom.fullScreen` = `Full screen` (F). | W0 |
| `legend` | `model.toolbar.legend` = `Legend` (L) | A popover: the five lines of the legend of v1, with the words of V2 — `Relationship`, `Is a`, `Equivalent to`, `Conflict`, `Waiting for approval` — and their details, where "companies" reads "ontologies". | W0 |
| `view` | `model.view.canvas` = `Canvas` · `model.view.list` = `List` | Section 5.5. | W1 |

The switch Model or Process joins the toolbar as its last control in wave 4, and only while a process is shown.

**Canvas.** Edge to edge under the toolbar, drawn by the renderer of v1 (UX specification section 2.1). The renderer draws, and keeps drawing, two lines over each title (`apps/studio/src/canvas/regions.ts`, `drawCompanies` and `drawDomains`): the name of the ontology in capitals with its subtitle under it, and the name of each domain product in capitals with its subtitle under it. Only their words change, through the catalogue (decision 9):

| Key | v1 text | V2 text |
|---|---|---|
| `canvas.company.sub` | `business as a product · {domains} domain products · {concepts} concepts` | `{domains, plural, one {# domain product} other {# domain products}} · {concepts, plural, one {# concept} other {# concepts}}` (no tagline) |
| `canvas.company.sources` | ` · {n} sources` | Not drawn: data sources are not on the canvas in version 1 (UX specification section 2.1) |
| `canvas.company.bound` | ` · {pct} % bound` | ` · {pct}% with data` (W1, with Data coverage) |
| `canvas.domain.sub` | `domain product · {owner} · v{version} · {n} concepts` | W1, with owner groups: `{owner} · version {version} · {n, plural, one {# concept} other {# concepts}}`. In W0 a domain product has no owner (L-108), so the line is `canvas.domain.subVersion` = `version {version} · {n, plural, one {# concept} other {# concepts}}`, with no owner and no `—` (decision 105) |
| `canvas.domain.pending` | ` · {n} pending` | ` · {n} awaiting approval` |
| `canvas.domain.bound` | ` · {bound} of {total} bound` | ` · {bound} of {total} with data` (W1) |
| `canvas.cell.awaitingApproval` | `awaiting approval` | Unchanged |
| `canvas.cell.bound` | `{records} records · {source} · fresh {fresh}` | `{records} records · {source} · {fresh}` (W1, with Data coverage) |
| `canvas.cell.noData` | `no data behind it` | Unchanged (W1, with Data coverage) |

The name of an ontology and its subtitle stay readable at any zoom: they are never drawn under 13.5 px for the name and 9.9 px for the subtitle on screen, so the frame Fit gives to several ontologies names each one; above those sizes they scale with the canvas as in v1. No cell, hull, region or relationship changes shape or size (decisions 97, 106).

An ontology with no concepts has no region to take its name from, since no cell stands for the ontology itself (US-025/C3). It keeps its name and subtitle on the canvas, drawn at the centre of its place, under the rules above (readable at any zoom, kept inside the canvas) and never under the docked `No concepts` block of decision 98; no cell, hull or region is drawn for it (decision 102).

A relationship draws no mark at its tip other than its arrow head. While it grows, its stroke alone shows it, the gradient of the stroke giving its direction; when its two concepts are too close for an arrow head, it ends without one. The soft round dot that the renderer of v1 drew at the tip in both cases (`apps/studio/src/canvas/links.ts`) is a glow, which UX specification section 2.2 forbids, and is not drawn (decision 104).

The canvas keys carried from v1 keep their plural form inside the key, as the renderer formats them. No key lies on the canvas.

**Proposal bar.** Section 5.4, hint `Describe a change to this model`. What it produces arrives in Changes and lighter on the canvas (D-111).

**Files.** Import in the page header and the key I open the Import page (B-08). A file dropped on the canvas opens the same page on its File step, with the file chosen. What the file is, is detected, not asked (v1); Read as lives only on the File step of B-08. When a file has been read, a toast says `model.import.read.one` = `1 proposal from {file}`, `.other` = `{count} proposals from {file}`, with `Open` (the Changes tab). While a document is read, the bar's caption shows `model.import.reading` = `Reading {file} · section {current} of {total}`.

**Export** opens the export dialog of v1: title `model.export.title` = `Export ontology`; `model.export.format` = `Format` (`OWL 2 · RDF/XML (.owl)`, `OWL 2 · OWL/XML (.owx)`, `OWL 2 · Turtle (.ttl)`, `OWL 2 · JSON-LD (.jsonld)`, `SKOS · Turtle (.skos.ttl)`, `Word document (.docx)`); `model.export.scope` = `Scope` (`model.export.scopeAll` = `Everything you can read`, `model.export.scopeOntology` = `This ontology`, `model.export.scopeDomain` = `One domain product`, which adds `Domain product`); `Cancel` and `model.export.confirm` = `Export`. Toast: `model.export.done` = `Exported {file}`.

**Inspector**: tabs `model.tab.details` = `Details` and `model.tab.changes` = `Changes {count}`.

**Details, nothing selected.** The title block: `model.details.ontology` = `Ontology` and the name. Its property list: Type, Status, Owner (W1, the owner groups of its domain products; decision 105), `model.property.liveRelease` = `Live release` (W1), `model.property.concepts` = `Concepts`, `model.property.relationships` = `Relationships`, `model.property.withData` = `With data` (W1), Modified, Modified by. Then the section `model.details.domainProducts` = `Domain products {count}`: one row per domain product with its colour dot, its name, its owners under it (W1), its version and its status badge, and its ⋯ menu: `model.domain.rename` = `Rename…`, `model.domain.colour` = `Change colour…`, `model.domain.owners` = `Change owners…` (W1), `model.domain.exportDefinition` = `Export definition` (W1), a divider, `model.domain.delete` = `Delete…`. Each is a proposal (FR-MOD-12). Under the rows, `model.domain.add` = `Add domain product`, which opens a form in place: `Name`, `model.domain.colourField` = `Colour` (the first of the nine categorical colours the ontology does not use), `Owners` (W1), and `Propose`. In wave 0 a domain product has no owner field (L-108, US-020/C6): the form holds Name and Colour only, `Change owners…` is absent from the ⋯ menu until W1, and no owner is shown anywhere — not on the row, in the canvas subtitle, in G-05 or in its inspector — never as `—`, which would say the owner is empty (decision 105).

**Details, a concept selected** (D-188). The title block: `model.details.concept` = `Concept`, the name, its status badge and its ⋯ menu. Then, every section open, in this order, each from the wave its server side exists in, absent before:

| Section | Content | Wave |
|---|---|---|
| (head) | The definition (`Concept.definition`, W0, L-057), as text; when it is null, `model.concept.noDefinition` = `No definition` in `--text-3`, never a drafted or invented one. A person who may propose on the concept's domain product sees under it `model.concept.addDefinition` = `Add definition` (null) or `model.concept.editDefinition` = `Edit definition`, which opens a text field in place (2,000 characters at most) with `Propose`: an `edit_definition` proposal; an emptied field proposes to clear it; the definition changes on approval only (decision 82); property list: Domain product, Version; `model.property.otherNames` = `Other names` from W1 (absent in wave 0: nothing can set them before wave 1, L-056, decision 80) | W0; Other names W1 |
| `model.concept.properties` = `Properties {count}`, with `+` | One row per property: its name; from W1 its type and its column (`--font-mono`), and the share filled as a percentage with a bar; an unbound property reads `No data behind it` in place of the share, never `0%` or `—` | W0; column and share W1 |
| `model.concept.data` = `Data` | Dataset, Table, Records, Checks (`{passed} of {total} passed`); without a binding, the No data behind it state with `Bind data` | W1 |
| `model.concept.relationships` = `Relationships {count}`, with `+` | One row per relationship, read whole: `{from} {action} {to}` | W0 |
| `States`, with `+` | The source property, a bar of the share of records in each state, then Step, State, Value, Records | W2 |
| `Rules`, `Metrics`, with `+` | — | W2 |
| `model.concept.usedBy` = `Used by` | Process, agent, action; Show on model on a process | W4 |
| `model.concept.history` = `History` | Its versions, newest first: version and date; two selected open `model.history.compare` = `Compare` | W1 |
| `model.concept.evidence` = `Evidence` | One row per proposal that created or changed the concept (`GET /v2/concepts/{conceptId}/evidence`), with its origin line as on the Changes card and its evidence: the sentence in quotation marks, and for a document its file and its place in it; or the ontology file; the speaker and the minute of a recording from W2. A proposal with no evidence (made before evidence was recorded) shows its origin line only, and one with `draftedBy` null shows its evidence only (decision 81). Evidence with `erased` true reads `model.proposal.evidenceErased` (decision 84). After the origin line, the row states what became of the proposal, from its `state` and `decidedAt`: ` · ` then `model.evidence.approvedOn` = `Approved {date}` or `model.evidence.rejectedOn` = `Rejected {date}`; nothing while it is open (`pending`, `half_approved`). So a model's draft reads `Drafted by AI · Approved {date}` once a person approved it: the origin stays told and the label no longer stands alone as an unapproved draft (NFR-PRV-05; decision 92). The approver's name joins as `model.evidence.approvedBy` = `Approved by {name} on {date}` when `ConceptEvidence` serves it; it does not yet | W0 |

A click on the heading of a section folds it, and the inspector remembers it. A `+` opens its form in place; a click on a row opens the same form on it. The forms:

| Form | Fields | Action |
|---|---|---|
| Property | `Name`, `common.column.type` = `Type`, `model.form.column` = `Column` (W1). On an existing property (opened from its row, US-020/C7): `Name`, and `Type` editable only for a declared property; a property read from a source or taught with a value shows its type as read-only text (L-103), the type `ref` of a read property as `model.form.type.ref` = `Reference`. A name another property of the concept holds is an error beside Name: `model.property.nameTaken` = `A property named {name} exists on {concept}.` (decision 103, worded as decision 83) | `Propose`, `Cancel`; on an existing property `Propose` sends an `edit_property`, and `model.property.remove` = `Remove property`, secondary in `--danger` at the left of the form's foot as `Delete relationship` (decision 101), sends a `remove_property`; nothing changes before an Owner approves. A refusal `409 property_in_use` stays in the form, on `--danger-soft`: `model.property.inUse` = `{property} is in use and cannot change yet.` followed by its uses, one per line, each read from the proposal that uses the property and named from the catalogue, never from the server's message: in wave 0 an open `edit_property` reads `model.property.use.change` = `Property change · {property}` and an open `remove_property` reads `model.property.use.removal` = `Property removal · {property}`, each with `Open` to its card in Changes (decision 103) |
| Relationship | `model.form.action` = `Action`, `model.form.to` = `To` | `Propose`, `Cancel`; on an existing relationship (opened from its row), also `shell.link.deleteRelation` = `Delete relationship`, a secondary button in `--danger` set apart at the left of the form's foot, which proposes the deletion like the relationship box (decision 85) and changes nothing until an Owner approves it (decision 101) |

The ⋯ menu of a concept, in the order of v1, with the wording of section 10 of the specification (no article): `model.concept.grow` = `Grow concept`, `model.concept.lineage` = `Lineage` (a check while it is on), `model.concept.expand` = `Expand…`; a divider; `model.concept.rename` = `Rename…`, `model.concept.move` = `Move to domain product…`; a divider; `model.concept.delete` = `Delete` (red). Each keeps its v1 rule of visibility and its v1 dialog, with these V2 changes:

- `Expand…` asks `model.expand.depth` = `Depth` and `model.expand.focus` = `Focus` and its action is `model.expand.suggest` = `Suggest`; the suggestions arrive in Changes as proposals marked `Drafted by AI`, lighter on the canvas, and are no longer listed in the dialog (D-111; a dialog holds no list).
- `Rename…` shows its impact first from wave 1, in place in the inspector (section 9.10).
- `Delete` opens, in place in the inspector, the impact of v1 as counts, then confirms with the v1 text, where "relations" reads "relationships": `model.delete.title` = `Delete {name}?`; `model.delete.body.one` = `Its descendant {names} and {count} relationships go with it. This is a proposal.`; `.other` = `Its {descendants} descendants ({names}) and {count} relationships go with it. This is a proposal.`; `model.delete.bodyNoDescendants` = `Its {count} relationships go with it. This is a proposal.`; action `Propose`.

**The card of a concept** (W0; US-021). The same panel in a card beside the concept after 300 ms of pointing, read-only: no ⋯, no `+`, no action. 360 px wide, at most 60% of the canvas's height, scrolls. Never over its concept, on the side with more room; stays while the pointer is on the concept or the card; does not open for the concept the inspector shows. `data-testid="concept-card"`.

**The "+" of the canvas** (W1; US-200). Pointing at a concept shows one `+` at its top right (`button` named `model.plus.label` = `Add to {concept}`). It opens one menu: a search field `common.search` = `Search`, then by kind, each from its wave: `model.plus.model` = `Model` — `Concept`, `Relationship`, `Property` (W1), `State` (W2); `Business logic` — `Rule`, `Metric` (W2); `Automation` — `Agent` (W4). The row under the pointer is previewed on the canvas as a dashed proposal; a choice opens its small form, which ends with Propose. `data-testid="canvas-plus"`, `canvas-plus-menu`.

**The two small boxes of the canvas** are those of v1, anchored to their concept and closed with × or Escape. The new-concept box ends with the button `Propose`. The relationship box keeps its three icons of v1 (UX specification section 2.2): propose (`button` named `model.box.propose` = `Propose`), suggest (`model.box.suggest` = `Suggest action`) and reverse the direction (`model.box.reverse` = `Reverse direction`); each icon carries its name as `aria-label` and `title`.

**Changes** (US-022). The tab header holds `model.changes.approveAll` = `Approve all` (gold) and `model.changes.rejectAll` = `Reject all`. The list holds one proposal card per proposal, oldest first, the conflicts first:

| Line | Content |
|---|---|
| Type and origin | `model.proposal.type.<type>` (`Concept`, `Relationship`, `Property`, `Domain product`, `Binding`, `Deletion`, `Rename`, `Move`, `Conflict`) and its origin, from `draftedBy`, which the server records: `model` reads `editor.draft.label` = `Drafted by AI`; `person` reads `model.proposal.by` = `Proposed by {name}`; `file` reads `model.proposal.fromFile` = `From {file}`; `engine` (W1, discovery) and `agent` (W4) take their lines with their waves. `draftedBy` null — a proposal made before the server recorded it — shows no origin line, only the type: never `Drafted by AI` and never `Proposed by`, which the server cannot vouch for (decision 81). A card is an open proposal, so `Drafted by AI` always holds on it, also after a first approval under four-eyes: the proposal is approved only when it leaves the list (NFR-PRV-05; decision 92) |
| What changes | For `edit_property` (type `model.proposal.type.property` = `Property`, from `Proposal.change` `PropertyChange`): the concept's name, then `Before` with the property's name and type and `After` with the new ones, in full, the type through the catalogue's type names; for `remove_property`, the concept's name, `Before` with the property, and under After `model.proposal.propertyRemoved` = `Property removed` (decision 103). For `edit_definition` (type `model.proposal.type.definition` = `Definition`): the concept's name, then `model.proposal.definitionBefore` = `Before` with the current definition (or `No definition`) and `model.proposal.definitionAfter` = `After` with the proposed one, in full; a proposal that clears it reads `model.proposal.definitionCleared` = `Definition removed` under After (decision 82). Otherwise: the server's heading (`New concept · Supply chain`), then the element's name and what was drafted for it, in full: the definition of a concept; the action and the two concepts of a relationship; the type and column of a property; the table and key of a binding; the old and new name of a rename. When a model drafted it, this block sits under `Drafted by AI`, so that the click that approves sees what it approves (D-111). |
| Evidence | From `evidence`: the sentence in quotation marks, and for a document its file and its place in it (W0); or the ontology file (W0); the counts and checks of a binding (W1); the speaker and the minute of a recording (W2). A proposal with no `evidence` (made before it was recorded) has no Evidence row. Evidence with `erased` true — its proposer was erased, and the sentence, the speaker and the file name were deleted with their personal data (FR-ACC-10) — keeps its row and reads, in `--text-3`, `model.proposal.evidenceErased` = `Erased with the personal data of its author`, never an empty quotation (decision 84) |
| Governor | `model.proposal.needsGovernor` = `Needs a Governor`, when it applies, in `--danger` |
| Actions | `Approve` (gold) and `Reject`; then the card's ⋯ menu (section 4.5) with `model.proposal.approveBranch` = `Approve branch ({count})` where `openBelow` is above 0 and `model.proposal.edit` = `Edit` for a pending draft (v1) |

- What the person may do on a card is read from `decision`, computed by the server for that person; the Studio never works it out from roles. `canDecide` true: Approve and Reject. `reason` `four_eyes`: Approve is disabled and one line says why — `model.proposal.fourEyes` = `Another person approves your own proposal.` on the person's own proposal, `model.proposal.fourEyesGiven` = `You gave the first approval. Another person gives the second.` after the person's first approval.
- `reason` `not_approver` or `governor_needed` (a Builder who is not an Owner of what it touches, or anyone but a Governor on a conflict): no Approve, no Reject and no ⋯; in their place one line names who approves, from `decision.approvers`, `model.proposal.approvedBy` = `{who} approve this.` (`Owners of {domainProduct}`, `Governors`), and the card keeps its evidence. A decided proposal leaves the list. Approve all and Reject all are absent for that person when no card has `canDecide` true.
- Approving an `edit_definition` whose concept's definition changed since it was proposed is refused (`409 definition_changed`, L-059). Nothing changes and the proposal stays open; the card keeps its Before and After and shows under them, on `--danger-soft`, `model.proposal.definitionChanged` = `The definition changed after this proposal. Reject it, then propose again from the current definition.` Reject stays; Approve is disabled on that card until the list is read again. The refusal is this line, not a toast (decision 89).
- Approving an `edit_property` or a `remove_property` whose property changed since it was proposed is refused (`409 property_changed`, L-103), as decision 89 for a definition: nothing changes, the proposal stays open, the card keeps its Before and After and shows under them, on `--danger-soft`, `model.proposal.propertyChanged` = `The property changed after this proposal. Reject it, then propose again from the current property.`; Approve is disabled on that card until the list is read again, Reject stays; the refusal is this line, not a toast (decision 103).
- Reject all confirms: `model.changes.rejectAll.title.one` = `Reject 1 proposal?`, `.other` = `Reject {count} proposals?`; body `model.changes.rejectAll.body` = `This rejects the proposals you can decide. This cannot be undone.`; action `Reject all`. A cascading Reject confirms as in v1.
- Approve all never approves a proposal that empties the model.
- Empty: `model.changes.empty.title` = `No changes waiting`; `model.changes.empty.sentence` = `What the bar, an import or a person proposes waits here for approval.`
- A toast confirms on the page: `model.changes.approved` = `{name} approved`.
- Approve all and Reject all act on the cards the person may decide.

**States of the Model.**

| State | Content |
|---|---|
| Empty | Centred on the canvas: `model.empty.title` = `No concepts`; `model.empty.sentence` = `Describe your business in the bar, or import an ontology file.`; action `Import`. The bar stays. When several ontologies are shown and the open one has none, the block does not sit over the canvas's middle, where it would hide the other ontologies' names: it docks at the bottom centre of the canvas, 16 px above the proposal bar, as wide as the bar (600 px at most, the canvas's width less 16 px a side below that), at every width (decision 98). |
| Loading | The skeleton of the toolbar and of the inspector; the canvas grey. |
| Partial | Changes did not load: the partial line in the tab. |
| Unavailable | The language model is down: the bar answers Not understood with its reason, and the line `state.unavailable.languageModel` sits under the toolbar. |
| No permission | Who can grant it: `Administrators of {workspace}`. |

Selectors: `model-canvas` (a `canvas` with `role="img"` named `model.canvas.label` = `Model of {ontology}`), `toolbar-<id>`, `inspector-tab-details`, `inspector-tab-changes`, `proposal-list` (cards with `data-row-id`), `proposal-approve`, `proposal-reject`, `changes-approve-all`, `changes-reject-all`, `concept-menu`, `concept-card`.

### 10.2 Import (B-08)

`…/items/:itemId/import`; W0 the file step for ontology files and documents; W1 the mapping step and repeated import; US-010, US-037. A step page (section 4.9), opened from Import in the header of Model and its key I, from New ontology, and by a file dropped on the canvas. Read as, the choice of v1 to read a file another way, lives here only, on the File step.

- Page header: breadcrumb `{workspace} › {ontology}`; title `model.import.title` = `Import`. The panel keeps Model active.
- Steps: `model.import.stepFile` = `File` · `model.import.stepMapping` = `Mapping` (W1).
- **File**: a drop zone with `model.import.choose` = `Choose file`, the formats the API reads as its helper; once a file is chosen, its name and size, and `model.import.detected` = `Detected as {reading}` with `model.import.readAs` = `Read as` to change it. Action: W0 `model.import.confirm` = `Import`, which reads the file and puts its proposals in Changes; W1, for an ontology file, `Continue`.
- **Mapping** (W1): above the table, the totals of what will be proposed, as label and value: `model.import.elements` = `Elements`, `model.import.new` = `New`, `model.import.equivalent` = `Equivalent`, `model.import.proposals` = `Proposals`. A table: `model.import.element` = `Element`, `Type` (`Concept`, `Relationship`, `Property`), `model.import.mapping` = `Mapping` (a select: `model.import.mapNew` = `New`, `model.import.mapEquivalent` = `Equivalent to`), `model.import.concept` = `Concept` (the existing concept, for Equivalent to). A repeated import of a newer file lists only what changed, with the chip `model.import.unchanged` = `Unchanged {count}` to show the rest. When nothing changed: `model.import.nothingChanged.title` = `Nothing changed`; `model.import.nothingChanged.sentence` = `{file} holds no change since its last import, on {date}.`; `Back` only. Action: `Back` and `Propose`.
- While a document is read: a progress line, `Reading {file} · section {current} of {total}`; the person can leave; a toast says when it ends.
- A document whose pages would pass the organization's monthly cap of pages read by text recognition is refused whole (L-107): nothing is read and nothing proposed. The File step keeps the file chosen and shows, on `--danger-soft` under it, `model.import.ocrCapReached` = `{file} was not read: this month's pages for text recognition are used up. Ask an administrator to raise the limit.`; Import stays disabled for that file (decision 105).
- A file that cannot be read: in place of the detected line, `model.import.failed` = `{file} could not be read: {reason}` and Choose file. The reason is selected by problem code (decision 107). Detection and upload use the same wording.
- While the upload is pending, Import shows progress. Cancel or leaving this page ends the request to read the document. An answer that arrives after that cannot start proposals or change the page. A reading stays with the ontology on which it began.
- When the monthly model allowance runs out, keep the allowance message beside the final sentence count, including after a whole-document reading falls back to sentences. The message remains visible with animations off.

### 10.3 Data (B-11)

`…/items/:itemId/data`; W1, state lists W2; US-032, US-033, US-034, US-008.

- Page header: breadcrumb `{workspace} › {ontology}`; title `model.data.title` = `Data`; primary `model.data.connect` = `Connect dataset`; secondary `model.data.discover` = `Run discovery`. On the Proposals tab, while proposals passed their checks, the primary becomes `model.data.approvePassed` = `Approve {count} passed` (gold).
- Tabs of the page (`role="tablist"`): `model.data.tab.proposals` = `Proposals {count}`, `model.data.tab.bindings` = `Bindings {count}`, `model.data.tab.coverage` = `Coverage`, `model.data.tab.datasets` = `Datasets {count}`.

| Tab | Table | Inspector |
|---|---|---|
| Proposals | `model.data.element` = `Element`, Type (`Concept`, `Property`, `Relationship`; `State list` W2), `model.data.binding` = `Binding` (`--font-mono`: a table, a column or a join), `model.data.result` = `Result` (`{count} rows`, `{percent} filled`, `{percent} unmatched`), `model.data.confidence` = `Confidence` (High, Medium, Low), `model.data.checks` = `Checks` (Passed or Failed) | The proposal: `Binding` and `Drafted by AI`; property list Type, Status, `Dataset`, `Table`, `model.data.key` = `Key`, `model.data.label` = `Label` (the property that labels its records), `Requested by` (who started the run), `model.data.checked` = `Checked`; section `model.data.checksSection` = `Checks`: Check, Result, `model.data.threshold` = `Threshold`, Status — rows `Rows`, `Key unique`, `Fill rate`, `Unmatched`, `Freshness`; section `model.data.columns` = `Columns`. Actions `Approve` (gold), `Reject`, `model.data.changeTable` = `Change table` |
| Bindings | Element, Type, Binding, Result, Checks, `Approved by` | The binding: Type, Status, Dataset, Table, Key, Label, Approved by, Approved on, Checked; Checks; Columns. Actions `model.data.lineage` = `Lineage`, `model.data.proposeChange` = `Propose change` |
| Coverage | Above it, as label and value: `Concepts`, `With data`, `model.data.noDataCount` = `No data behind it`, `model.data.propertiesBound` = `Properties bound` (`{bound} of {total}`). Table: Concept, Domain product, Properties bound, Records (a concept without data reads `No data behind it`, never `0` or `—`), `model.data.coverage` = `Coverage` — the text `model.data.bound` = `Bound`, `model.data.partly` = `Partly bound` or `No data behind it` with `Bind data` for a person who may | — |
| Datasets | `Dataset`, `Data source`, `Tables`, `model.data.bindingsCount` = `Bindings`, Status, Approved by | The dataset's summary and Open |

- Approving a binding whose check failed asks for a reason. The failed checks are already shown, with their thresholds, in the Checks section of the inspector; the dialog states only their count and asks the reason: title `model.data.ackTitle` = `Approve {element} with a failed check?`, body `model.data.ackBody.one` = `1 check failed.`, `.other` = `{count} checks failed.`, field `Reason` (required), action `Approve`.
- Change table opens a form in place in the inspector: `Table`, `Key`, and Propose; the same checks run.
- Empty, no dataset connected: `model.data.empty.title` = `No dataset connected`; `model.data.empty.sentence` = `Connect a dataset to bind the concepts of {ontology} to data.`; action `Connect dataset`.
- No proposals: `model.data.noProposals.title` = `No proposals`; `model.data.noProposals.sentence` = `Run discovery to propose bindings.`; action `Run discovery`.
- No bindings yet: `model.data.noBindings.title` = `No bindings`; `model.data.noBindings.sentence` = `A binding appears here once an owner approves it.`; action, while proposals wait, `model.data.openProposals` = `Open proposals`.

### 10.4 Discovery Run (B-12)

`…/items/:itemId/discovery/:runId`; W1; US-032, US-201. A long job (UX specification section 6).

- Page header: breadcrumb `{workspace} › {ontology} › Data`; title `model.discovery.title` = `Discovery`; status `Running`, `Passed` or `Failed`; primary `model.discovery.review` = `Review proposals`, which opens Data › Proposals.
- The progress line: `model.discovery.progress` = `{step} · {done} of {total}`, then the steps as a table: `model.discovery.step` = `Step`, `Result`, `Status` — `model.discovery.readSchema` = `Read schema`, `model.discovery.profile` = `Profile columns`, `model.discovery.propose` = `Propose bindings`, `model.discovery.check` = `Check proposals`.
- Under it, the first ten proposals: Concept, Binding, Rows, Confidence, Checks, and `model.discovery.all.one` = `1 proposal`, `.other` = `All {count} proposals`.
- The person can leave; a toast says `model.discovery.done.one` = `Discovery finished: 1 proposal`, `.other` = `Discovery finished: {count} proposals`, with Open. A failed step shows its reason in its row and `Retry`.

### 10.5 Test And Release (B-17)

`…/items/:itemId/test-and-release`; W1, target questions W3; US-040.

- Page header: breadcrumb `{workspace} › {ontology}`; title `release.title` = `Test and release`; primary `release.sendToTest` = `Send to Test`.
- With several domain products, a menu at the top of the content: `release.domainProduct` = `Domain product` with the one shown.
- Section `release.changes` = `Changes since Live {count}`: a table `release.change` = `Change` (Concepts, Relationships, Properties, Bindings, Domain products), `release.count` = `Count`, `release.detail` = `Detail` (the names, cut with `+{count}`).
- Section `release.checks` = `Checks {count}`: Check, Result, Status, with the time of the last run under the heading: `release.lastRun` = `Last run {date}`.
- Send to Test freezes the candidate and opens the Release page.
- Empty, nothing changed since Live: `release.empty.title` = `No changes since Live`; `release.empty.sentence` = `Approved changes to {domainProduct} gather here before a release.`; no action.

### 10.6 Release (B-18)

`…/items/:itemId/releases/:releaseId`; W1; US-040 to US-043, US-195. Listed in Governance › Releases.

- Page header: breadcrumb `{workspace} › {ontology} › Test and release`; title `{domain product} {version}`; status `In test`, `Live`, `Blocked` (a check failed), `Retired` (replaced, or withdrawn by Back to draft). Actions, only those the viewer may take now: In test — `release.goLive` = `Go Live` (gold, Owner), `release.backToDraft` = `Back to draft`, `release.compare` = `Compare`; Live — `release.rollBack` = `Roll back` (Owner or Governor), `Compare`. The ⋯ holds `release.exportOwl` = `Export as OWL` once the release is Live.
- Content, four sections in order (UX specification section 8.4): `release.whatChanges` = `What changes` (Change, Count, Detail); `release.checks` = `Checks` (Check, Result, Status; a failed check opens to its evidence, and there is no override control); `release.impact` = `Impact` (`release.impact.element` = `Element`, `release.impact.usedBy` = `Used by`: in wave 1 the ontologies that reuse a changed concept and the releases it blocks); `release.approvals` = `Approvals` (`Role`, `release.approver` = `Approver`, Status: `Waiting`, `Approved`, `Rejected`).
- Inspector, with nothing selected: Type `Release`, Status, `Domain product`, `Ontology`, `release.frozen` = `Frozen`, `release.liveSince` = `Live since`, `Requested by`, and the section `release.notes` = `Release notes`, which names the conflicts left open. With a change or a check selected: its detail and evidence.
- Roll back asks for a reason: title `release.rollBack.title` = `Roll back {release}?`, body `release.rollBack.body` = `{previous} becomes Live again at the next read.`, field `Reason` (required), action `Roll back`. Back to draft confirms: `release.backToDraft.title` = `Send {release} back to draft?`, body `release.backToDraft.body` = `The candidate is withdrawn and stays in the history.`
- Blocked: above the sections, `release.blocked.line.one` = `1 check failed. Fix it and send to Test again.`, `.other` = `{count} checks failed. Fix them and send to Test again.`
- Toasts: `release.isLive` = `{release} is Live`; `release.rolledBack` = `{release} is Live again`.
- **Compare** (`…/releases/:releaseId/compare/:otherId`, US-043): two releases side by side, then one table: `release.compare.element` = `Element`, `release.compare.change` = `Change` (`Added`, `Changed`, `Removed`), `release.compare.approvedBy` = `Approved by`.

## 11. Data Source And Dataset

### 11.1 New Data Source (B-30)

`/workspaces/:workspaceId/new/data-source`; W1; US-030, US-031, US-180. Administrators of the workspace. A step page (section 4.9): `data.new.connection` = `Connection` · `data.new.scope` = `Scope` · `data.new.limits` = `Limits`. A done step shows its summary under its name (`Microsoft SQL Server`; `{schemas} schemas, {tables} tables`).

- Page header: breadcrumb `{workspace} › New`; title `data.new.title` = `New data source`.
- **Connection**: `Name`; `data.field.type` = `Type` (the systems the API supports); `data.field.server` = `Server`; `data.field.port` = `Port`; `data.field.database` = `Database`; `data.field.network` = `Network`, a radio group `data.network.public` = `Public endpoint` · `data.network.private` = `Private link`; `data.field.account` = `Account`; `Password`. Then `data.testConnection` = `Test connection` and, beside it, `data.lastTested` = `Last tested {date}`. The test lists its results in a table `data.test.check` = `Check`, `Result`, `Status`: `data.test.server` = `Server`, `data.test.signIn` = `Sign-in`, `data.test.permission` = `Permission`. A write privilege fails Permission and asks for an acknowledgement: `data.test.writeWarning` = `This account can write to {database}. Ontaix sends only read queries; a read-only account is safer.` and the checkbox `data.test.acknowledge` = `Continue with this account`. Continue is enabled once the test passed or the warning is acknowledged. The password is sent to the secret store and never shown again.
- **Scope**: `data.field.datasetName` = `Dataset name` (the first dataset, US-180); `data.scope.schemas` = `Schemas`, a table with a checkbox, `data.column.schema` = `Schema`, `Tables`, `data.column.columns` = `Columns`; a row opens to its tables and their columns, each with a checkbox. Under it, what is chosen: `data.scope.chosen` = `{tables} tables, {columns} columns` (each count with its `.one` form: `1 table`, `1 column`).
- **Limits** (US-031): `data.limits.timeout` = `Statement timeout`, `data.limits.rows` = `Rows per query`, `data.limits.concurrent` = `Concurrent queries`, `data.limits.hours` = `Allowed hours` (days and a period, `06:00–22:00`), `data.limits.daily` = `Queries per day`, `data.limits.replica` = `Read replica` (optional). Action `data.new.connect` = `Connect data source`.
- After: the data source opens on Overview; toast `data.connected` = `Data source {name} connected`.

### 11.2 Data Source (B-31)

`…/items/:itemId/:section`; W1; US-030, US-031, US-036, US-039, US-158. Sections, in the panel: `data.section.overview` = `Overview`, `data.section.tables` = `Tables {count}`, `data.section.checks` = `Checks`, `data.section.drift` = `Drift`, `data.section.limits` = `Limits`, Connections, Settings. Query history joins in wave 6, only where the data source keeps one.

- Page header on every section: breadcrumb `{workspace} › {data source}`; title the section; status `Live`, `Paused` or `At risk`; primary `data.newDataset` = `New dataset`; secondary `Test connection` and `data.pause` = `Pause` (or `data.resume` = `Resume`).
- **Overview** is the picture of the editor (section 5): the system as a map — each schema a region with its name, each table a card with its name, its rows, its last change and, where it holds restricted columns, a lock with their number. Its list view is the Tables section. Inspector, nothing selected: Type `Data source`, Status, Owner, `data.property.system` = `System`, Server, Database, Account, Permission (`data.permission.readOnly` = `Read-only`), Last tested, Modified, Modified by; a table selected: Type `Table`, Schema, Rows, Columns, `data.property.restricted` = `Restricted columns`, `data.property.lastChange` = `Last change`, `data.property.datasets` = `Datasets`.
- **Tables**: chips by schema with their counts; search `data.tables.search` = `Find a table`; table `Table` (`--font-mono`), Rows, Columns, Restricted columns, Last change, Datasets.
- **Checks**: table Check, Result, Status, `data.checks.lastRun` = `Last run`: Server, Sign-in, Permission, `data.checks.writePrivileges` = `Write privileges`, `data.checks.schema` = `Schema`, `data.checks.freshness` = `Freshness`.
- **Drift** (US-036): table `data.drift.detected` = `Detected`, Table, `data.drift.change` = `Change`, `model.data.bindingsCount` = `Bindings`, `data.drift.atRisk` = `Releases at risk`. Empty: `data.drift.empty` = `No change to the bound tables.`
- **Limits**: the form of the Limits step, with Save changes and Discard.
- **Pause** confirms: title `data.pause.title` = `Pause {name}?`; body `data.pause.body` = `Running queries are cancelled, and new ones are refused until you resume.`; action `Pause`. A paused data source shows who paused it and when: `data.pausedBy` = `Paused by {name}, {date}`.
- Unavailable: `{name} cannot be reached. Last reached {date}.`, at the top of every section; the rest of the product keeps working.
- Delete (in Settings) shows its impact first, in place on the Settings page: its datasets, the bindings that go, and the elements that will read `No data behind it` (US-039).

### 11.3 New Dataset (B-32)

`/workspaces/:workspaceId/new/dataset`; W1; US-180. One short page: `Location` with Change; `Name`; `data.field.dataSource` = `Data source`; `data.field.tablesAndColumns` = `Tables and columns`, a checklist by schema that opens to tables and columns, with the count chosen; `Cancel` and `data.newDataset.create` = `Create dataset`. The editor opens on Tables. With no data source in the workspace, in place of the form: `data.newDataset.noSource.title` = `No data source`; `data.newDataset.noSource.sentence` = `A dataset reads the tables of a data source of this workspace.`; action `New data source`. A data source that is paused or cannot be reached lists no tables: the Unavailable line, and Create dataset disabled.

### 11.4 Dataset (B-33)

`…/items/:itemId/:section`; W1; US-180, US-181, US-158. Sections: `data.dataset.tables` = `Tables {count}`, `data.dataset.history` = `History {count}`, Connections, Settings.

- Page header: breadcrumb `{workspace} › {dataset}`; title the section; status `Live`, followed by the name of its data source as a link (`--text-3`); primary `data.dataset.addTable` = `Add table`.
- **Tables** is the picture: one card per table, with its name (`--font-mono`) and its columns as rows — `data.column.column` = `Column`, `Type`, `data.column.property` = `Property` (`—` when unbound), and a lock where the property is restricted. A line joins two cards where a binding uses a join. The list view lists the columns (section 5.5). The proposal bar, with the hint `Describe a change to this dataset`, where the API drafts changes to a dataset.
- Inspector: nothing selected — Type `Dataset`, Status, Owner, Data source, Version, Modified, Modified by; a table — Type `Table`, Schema, Rows, Columns, Key, Last change, `data.property.boundConcept` = `Bound concept`; a column — Type `Column`, `data.property.dataType` = `Data type`, Property, `data.property.restrictedType` = `Restricted` (`Personal data`, `Confidential` or `—`).
- Add table opens a menu of the tables of the data source the dataset does not hold, with a search. Removing a table or a column that a binding uses shows its impact first (section 9.10); once confirmed, the dependent elements are `At risk`.
- **History**: table `data.history.version` = `Version`, `data.history.date` = `Date`, `Modified by`, `data.history.change` = `Change`, and `data.history.restore` = `Restore` on every row but the current one; two rows selected enable `Compare` in the page header.
- Empty, a dataset with no table: `data.dataset.empty.title` = `No tables`; `data.dataset.empty.sentence` = `Add the tables of {dataSource} that ontologies may read.`; action `Add table`.

## 12. Catalog, Monitor, Governance, Admin Portal And Operator's Portal

Every page of these areas is a list of the whole organization, filtered by the person's scope (US-004, US-132). Each has, in its page header, the area as breadcrumb and the page as title, and in its toolbar the chip `common.filter.workspace` = `Workspace` (value `All` or a name) wherever the list holds items of workspaces. CSV export is in the Data Table (section 4.4).

### 12.1 Catalog

| Page | Wave | Columns | Chips and actions | Inspector |
|---|---|---|---|---|
| Items (G-04) `/catalog/items` | W1 | Name, Type, Workspace, Folder, Owner, Status | Chips by type; search `catalog.items.search` = `Find an item` | As B-02: the item, Connected to, Used by; `Open`, `catalog.lineage` = `Lineage` |
| Domain products (G-05) `/catalog/domain-products` | W0; status, coverage, release, No owner and the table tools of US-132 W1 | `catalog.column.domainProduct` = `Domain product`, `catalog.column.ontology` = `Ontology`, Owner (W1; absent in W0, decision 105), Version, Concepts, `catalog.column.coverage` = `Coverage` (W1, `{withData} of {concepts}`), Status (W1, US-040 and US-041: read from the releases of the domain product; decision 65) | W0 as v1: search, filter, sort, pages; selection with `Delete selected ({count})`; primary `catalog.domain.new` = `New domain product` (a dialog: `Ontology`, `Name`, `Colour` in W0; from W1 `Ontology`, `Name`, `Owners`, the colour then being the first free one, changed later; action `Propose`); W1 adds the column chooser, the CSV export and the Workspace chip; row ⋯ Rename…, Change colour…, Change owners… (W1), Export definition (W1), Delete…; W1 bulk `catalog.domain.showOnModel` = `Show on model` (several ontologies in one view, US-154) | Property list of the domain product: Type, Status (W1, decision 65), Owner (W1, decision 105), Ontology, Workspace (W1, US-132, decision 66), Version, Live release (W1), Concepts, Modified (W1, US-023, decision 67), Modified by (W1, US-023, decision 67) |
| Concepts (G-08) `/catalog/concepts` | W0; Records, the chips and the table tools of US-132 W1 | `catalog.column.concept` = `Concept`, `catalog.column.definition` = `Definition` (W0: the list of wave 0 reads the carried `Concept`, which serves `definition`; from W1 it reads `ConceptRow.definition`; a null definition reads `—`, an empty value of a concept that exists, cut to one line with the whole text in its `title`; decision 82), Domain product, `catalog.column.home` = `Home` (the ontology), Records (W1; a concept without data reads `No data behind it`, never `0` or `—`), Status | W0 as v1: search `Find a concept`, filter, sort, pages; selection with `Delete selected ({count})`; row ⋯ Open, Lineage, Rename…, `Move to domain product…`, Delete…; W1 chips `catalog.chip.withData` = `With data`, `catalog.chip.noData` = `No data behind it`, column chooser, CSV export. In wave 0, `catalog.concepts.emptyModel` = `Empty model…`: it opens, in place above the list, a block with one read-only field that lists the ontologies emptied — the reset of wave 0 empties every ontology of the organization, as in v1, so nothing is chosen — labelled `catalog.concepts.emptyModelOntology` = `Ontology` for one and `catalog.concepts.emptyModelOntologies` = `Ontologies` for several (decision 72), then the counts of what leaves (`{concepts} concepts and {relationships} relationships leave the model, and {proposals} open proposals are rejected.`) and `Propose`; it moves to Settings in wave 1 | — |
| Relationships (G-08) `/catalog/relationships` | W0; Data W1 | `catalog.column.from` = `From`, `catalog.column.relationship` = `Relationship`, `catalog.column.to` = `To`, Domain product, `catalog.column.data` = `Data` (W1: `Bound` or `No data behind it`), Status | Search `Find a relationship`; row ⋯ Edit…, Delete… | — |
| Bindings (G-09) `/catalog/bindings` | W1 | Element, Type, Ontology, Dataset, Binding, Checks, Freshness, Status | Chips by type of element; search `Find a binding` | The binding, as in B-11 |
| Lineage (G-07) `/catalog/lineage` | W1 | A map read left to right in the columns of UX specification section 8.30 that hold something in the wave: in W1 `catalog.lineage.data` = `Knowledge and data`, `catalog.lineage.model` = `Model`, `catalog.lineage.people` = `People and systems` | Chips `catalog.lineage.start` = `Start`, `catalog.lineage.period` = `Period`, `catalog.lineage.release` = `Release`. Under the map, `catalog.lineage.use` = `Use in the period`: a table Name, Type, `catalog.lineage.reads` = `Reads`, `catalog.lineage.lastRead` = `Last read`. Its list view is a table From, To, Type | The selected node: its property list and Open |
| Connection map (G-04) `/catalog/connection-map` | W1 | A map, each type of item in its column, from Knowledge and data sources to People, as UX specification section 8.30; only columns that hold something in the wave | Chips Workspace, `catalog.map.connections` = `Connections {count}`, `catalog.map.waiting` = `Waiting {count}`. List view: From, To, Status, Approved by | The selected item, as in Items |

Empty, first use, for each page (a title and one sentence; no action, as the Catalog creates nothing):

| Page | Title | Sentence |
|---|---|---|
| Items | `catalog.items.empty.title` = `No items` | `catalog.items.empty.sentence` = `Items appear here when a workspace creates them.` |
| Domain products | `catalog.domains.empty.title` = `No domain products` | `catalog.domains.empty.sentence` = `A domain product is created with its ontology.` |
| Concepts | `catalog.concepts.empty.title` = `No concepts` | `catalog.concepts.empty.sentence` = `Concepts appear here once they are approved in an ontology.` |
| Relationships | `catalog.relationships.empty.title` = `No relationships` | `catalog.relationships.empty.sentence` = `Relationships appear here once they are approved in an ontology.` |
| Bindings | `catalog.bindings.empty.title` = `No bindings` | `catalog.bindings.empty.sentence` = `Bindings appear here once an owner approves them.` |
| Lineage | `catalog.lineage.empty.title` = `No starting point` | `catalog.lineage.empty.sentence` = `Pick a starting point to see where it comes from and what uses it.` |
| Connection map | `catalog.map.empty.title` = `No connections` | `catalog.map.empty.sentence` = `Connections appear here once they are approved.` |

### 12.2 Monitor

| Page | Wave | Content |
|---|---|---|
| Quality (G-09) `/monitor/quality` | W1 drift; rule results W2 | Section `monitor.quality.drift` = `Drift {count}`: table Detected, `Data source`, Table, Change, Bindings, Releases at risk. Empty: `monitor.quality.noDrift` = `No change to the bound tables.` |
| Cost (G-15) `/monitor/cost` | W0 (carried) | Page header: the period of the month as a value (`1–17 Dec 2026`). Four figures, as label and value, each with its unit: `monitor.cost.calls` = `Language model calls`; `monitor.cost.tokens` = `Tokens` (`{used} of {cap}`, or `Disabled` when the cap is 0); `monitor.cost.ocr` = `Pages read by text recognition` (`{used} of {cap}`, or `Disabled`); `monitor.cost.estimate` = `Estimated cost` (the amount through `format.ts`, `€38.60`). Then `monitor.cost.byPurpose` = `By purpose`: Purpose, Calls, `monitor.cost.pages` = `Pages`, `monitor.cost.cost` = `Cost`; the purposes `monitor.purpose.bar` = `Proposal bar`, `monitor.purpose.expand` = `Concept expansion`, `monitor.purpose.documents` = `Document reading`, `monitor.purpose.ocr` = `Text recognition`. With no call: `monitor.cost.none` = `No language model call this month`. Unavailable: the Unavailable line and the figures at `—`. |

Agents, Actions and Approvals join Monitor in waves 4 and 5.

### 12.3 Governance

| Page | Wave | Content |
|---|---|---|
| Overview (G-01) `/governance/overview` | W0 the figures of v1; W1 coverage and open risks | W0: four figures, each a link to its list — `governance.overview.ontologies` = `Ontologies`, `governance.overview.concepts` = `Concepts`, `governance.overview.relationships` = `Relationships`, `governance.overview.waiting` = `Proposals waiting`. From W1 the figures of FR-GOV-01 that exist: `governance.overview.coverage` = `Coverage` (`{withData} of {concepts}`, concepts with data) and `governance.overview.risks` = `Open risks`; then the table `Open risks {count}`: `governance.risk.risk` = `Risk`, `governance.risk.elements` = `Elements` — in W1 `governance.risk.noOwner` = `Element without an owner`, `governance.risk.staleData` = `Stale data`, `governance.risk.releaseAtRisk` = `Release at risk`; each row opens its list. With no open risk the table keeps its rows, each at 0, and the line `governance.risk.none` = `No open risk. Last checked {date}.` Certified share and usage join in W2, the risks of agents in W4, deprecated elements in W3. |
| Releases (G-06) `/governance/releases` | W1 | Chips by status; table `Release`, Ontology, Status, Live since, Approved by, `governance.releases.changes` = `Changes`, Checks; two rows selected enable `Compare`. A row opens B-18. Empty: `governance.releases.empty.title` = `No releases`; `governance.releases.empty.sentence` = `A release appears here once a domain product is sent to Test.` |
| Audit log (G-17) `/governance/audit-log` | W0 filter, search, export; W1 verify the chain, actor and subject | Chips by category, each with the rule that puts an entry in it: `governance.audit.category.approvals` = `Approvals` (an entry tied to a proposal: proposed, approved, rejected), `governance.audit.category.access` = `Access` (sign-in, account and membership), `governance.audit.category.settings` = `Settings` (a change of a setting), `governance.audit.category.other` = `Other` (every other entry). A chip shows only when its category holds entries, and the row of chips only when two or more chips show. A setting change reads, in Event, `governance.audit.event.settingChanged` = `Setting changed`, and in Object the setting's name and its new value, `governance.audit.object.setting` = `{setting}: {value}` (`Four-eyes approval: Enabled`), read from the entry's `detail` (`setting_changed`: `key` and `value`, L-063), never from its text, with the names and values of the table "Settings in the audit log" below; it carries no approval badge, as it is not an approval (decision 70). Every other Event is named from the catalogue, never by the entry's stored `kind`, as the table "Events in the audit log" below gives it (decision 100). Search `governance.audit.search` = `Find an entry`; table `governance.audit.date` = `Date`, `governance.audit.actor` = `Actor`, `governance.audit.subject` = `Subject` (W1: the person whose rights applied, or `—`), `governance.audit.event` = `Event`, `governance.audit.object` = `Object`. Names come from identifiers at display time (FR-AUD-01). An entry written by the platform operator in a support session reads, in Actor, `governance.audit.actorSupport` = `{actor} · support session`, `{actor}` the operator's name, in waves 0 and 1 alike; from W1 its Subject also reads `governance.audit.supportSession` = `Support session` (decision 74). Empty: `governance.audit.empty.title` = `No entries`; `governance.audit.empty.sentence` = `Every proposal, approval, sign-in and setting change is written here.`; no action (decision 75). With filters or a search that match nothing, Empty, filtered of section 7. W1 action `governance.audit.verify` = `Verify chain`, whose result stays on the page: `governance.audit.verified` = `Chain verified on {date}: {count} entries, no broken link.` or, in `--danger`, `governance.audit.broken` = `Broken link at entry {number}, {date}.` |

**Events in the audit log.** The Event column names the entry's `kind` (`AuditEntryV1.kind`, L-102) from the catalogue, never the code, in the words of V2; a kind the catalogue does not name fails the wording test (decision 100). A decision on a proposal reads its proposal and, beside it, the status badge `Approved` or `Rejected` from `ok`:

| `kind` | Event |
|---|---|
| `concept` | `governance.audit.event.concept` = `Concept proposal` |
| `spec` | `governance.audit.event.spec` = `Specialisation proposal` |
| `relation` | `governance.audit.event.relation` = `Relationship proposal` |
| `source` | `governance.audit.event.source` = `Data source proposal` |
| `bind` | `governance.audit.event.bind` = `Binding proposal` |
| `attr` | `governance.audit.event.attr` = `Property proposal` |
| `change` | `governance.audit.event.change` = `Change proposal` |
| `reference` (W1) | `governance.audit.event.reference` = `Concept reference proposal` |
| `setting` | `governance.audit.event.settingChanged` = `Setting changed`, no badge (decision 70) |
| `appearance` | `governance.audit.event.appearance` = `Appearance changed` |
| `company` | `governance.audit.event.company` = `Ontology changed` |
| `edit` | `governance.audit.event.edit` = `Proposal edited` |
| `export` | `governance.audit.event.export` = `Model exported` |
| `groups` | `governance.audit.event.groups` = `Group membership changed` |
| `learning` | `governance.audit.event.learning` = `Learning changed` |
| `list` | `governance.audit.event.list` = `Domain product shown or hidden` |
| `speech` | `governance.audit.event.speech` = `Voice input token issued` |
| `roles` | `governance.audit.event.roles` = `Role changed` |
| `agents` | `governance.audit.event.agents` = `Agent changed` |
| `auth`, `platform` | The O-01 name of the entry's `action`, `operator.audit.event.<action>` (section 12.5); `—` when `action` is null |

Only the decisions on a proposal, from `concept` to `reference`, take a badge.

**Settings in the audit log.** Every setting key the organization's settings hold has a name in the catalogue, so that an entry stays readable after its setting leaves the pages (L-039); a test fails when a key of `Settings` has none. `{setting}` is the name below; `{value}` is `common.value.enabled` = `Enabled` or `common.value.disabled` = `Disabled` for a switch, the interval as `5 min`, `15 min`, `1 h` or `governance.audit.value.daily` = `Daily` for Refresh, the number through `format.ts` for a cap (`Disabled` at 0), and for a list setting, whose value is the number of its entries (`{ entries }`), never the entries, `governance.audit.value.hosts.one` = `1 host`, `.other` = `{count} hosts` for the allowed hosts. These come from the entry's `detail` of kind `setting_changed` (`key`, `value`, L-063). An entry mirrored from the platform log carries the platform detail and reads, in Object, the same Detail text as O-01 (section 12.5), so the reason of a support session is read in the organization's own log. `approvalRequired` and `readOnlyConnectors` are locked on and never change, so they have no entry (decision 88).

| Key | `{setting}` |
|---|---|
| `liveTeaching` | `admin.feature.liveCapture` = `Live capture` |
| `voice` | `admin.feature.voice` = `Voice input` |
| `importDocs` | `admin.feature.uploads` = `Uploads` |
| `notifyOwners` | `admin.feature.notifyOwners` = `Notify domain owners` |
| `animations` | `admin.feature.animations` = `Animations` |
| `twoApprovers` | `admin.policy.fourEyes` = `Four-eyes approval` |
| `everyoneTeaches` | `governance.audit.setting.everyoneTeaches` = `Members propose changes` |
| `autoAttrs` | `governance.audit.setting.autoAttrs` = `Approve discovered properties` |
| `multiCompany` | `governance.audit.setting.multiCompany` = `Several ontologies in one view` |
| `crossCompany` | `governance.audit.setting.crossCompany` = `Ontologies may interact` |
| `companyCreation` | `governance.audit.setting.companyCreation` = `Ontology creation` |
| `coverageDefault` | `governance.audit.setting.coverageDefault` = `Coverage by default` |
| `legend` | `governance.audit.setting.legend` = `Relationship legend` |
| `refresh` | `governance.audit.setting.refresh` = `Refresh interval` |
| `agentAccess` | `governance.audit.setting.agentAccess` = `Agent access` |
| `costCap` | `governance.audit.setting.costCap` = `Agent cost cap` |
| `llmMonthlyTokenCap` | `governance.audit.setting.llmMonthlyTokenCap` = `Monthly token cap` |
| `ocrMonthlyPageCap` | `governance.audit.setting.ocrMonthlyPageCap` = `Monthly text recognition pages` |
| `egressAllowlist` | `governance.audit.setting.egressAllowlist` = `Allowed hosts` |

Recommendations, Value and Evidence packs join Governance in wave 6.

### 12.4 Admin Portal

Panel headings: `admin.panel.access` = `Access` — Users, Groups, Roles and scopes, Row-level security, Restricted properties (W1); `admin.panel.settings` = `Settings` — Organization, Policies (W0), Single sign-on, Data processing (W1); Provisioning (W7) and Channels (W5) join later. The settings pages are forms (R16): sections of labelled fields and switch rows, saved by `Save changes` with `Discard`; each change is audited.

| Page | Wave | Content |
|---|---|---|
| Organization (G-19) `/admin/organization` | W0 | Section `admin.org.general` = `General`: Name. Section `admin.org.features` = `Features`, switch rows: `admin.feature.liveCapture` = `Live capture`, `admin.feature.voice` = `Voice input`, `admin.feature.uploads` = `Uploads`, `admin.feature.notifyOwners` = `Notify domain owners`, `admin.feature.animations` = `Animations`; Personal agents joins in W6. One helper line each, from v1, rewritten as a fact: `admin.feature.animationsHelp` = `Disabled: cells are placed directly, for everyone.` |
| Policies (G-19) `/admin/policies` | W0 four-eyes; W1 the rest | Section `admin.policy.approvals` = `Approvals`: switch `admin.policy.fourEyes` = `Four-eyes approval` (W0, the "Two approvers" of v1), helper `admin.policy.fourEyesHelp` = `Enabled: a proposal needs the approval of another person.` From W1: `admin.policy.sessions` = `Sessions` — `admin.policy.idle` = `Idle timeout`, `admin.policy.maxLength` = `Maximum length`; `admin.policy.retention` = `Retention` — `admin.policy.bin` = `Recycle bin` (helper `7–90 days`), `admin.policy.audit` = `Audit log` (helper `1 year at least`); `admin.policy.data` = `Data` and `admin.policy.model` = `Language model` — what may be shown, stored or sent, each a switch row with one sentence of effect (US-006); `admin.policy.budgets` = `Budgets` — the monthly language model budget. The review period of agents joins in W4. |
| Single sign-on (G-19) `/admin/single-sign-on` | W1 | Switch row `admin.sso.status` = `Single sign-on`, enabled only after a passed test. Section `admin.sso.oidc` = `OpenID Connect`: `admin.sso.issuer` = `Issuer`, `admin.sso.clientId` = `Client ID`, `admin.sso.secret` = `Client secret` (sent to the secret store, never shown again), `admin.sso.redirect` = `Redirect address` (read-only, with `common.copy` = `Copy`). Section `admin.sso.newUsers` = `New users`: `admin.sso.defaultGroup` = `Default group`; switch row `admin.sso.localAccounts` = `Local accounts`. Actions `admin.sso.test` = `Test sign-in`, Save changes. |
| Data processing (G-19) `/admin/data-processing` | W1 | Table `admin.processing.processing` = `Processing`, `admin.processing.region` = `Region`, `admin.processing.subprocessor` = `Sub-processor`, `admin.processing.content` = `Client content`; values from the API (FR-ADM-02). |
| Users (G-16) `/admin/users` | W1 | Primary `admin.users.invite` = `Invite user` (a dialog: `Email`, `admin.users.groups` = `Groups`; action `admin.users.sendInvitation` = `Send invitation`). Chips by access; search `Find a user`. Table Name, `common.field.email` = `Email`, Groups, `admin.users.roles` = `Roles`, `admin.users.signIn` = `Sign-in` (`Local account`, `Single sign-on`), `admin.users.twoStep` = `Two-step verification` (`Enrolled` or `—`), `admin.users.lastSignIn` = `Last sign-in`, `admin.users.access` = `Access` (`Enabled`, `Disabled`, or `Waiting` for an invitation not yet accepted). Row ⋯: `admin.users.disable` = `Disable` / `admin.users.enable` = `Enable`, `admin.users.resetTwoStep` = `Reset two-step verification…`, `admin.users.resend` = `Send invitation again`, a divider, `admin.users.remove` = `Remove from organization…` (red). Inspector: Type `User`, Access, Email, Sign-in, Two-step verification, `admin.users.invitedBy` = `Invited by`, `admin.users.joinedOn` = `Joined on`, Last sign-in; section Groups. |
| Groups (G-16) | W1 | Primary `admin.groups.new` = `New group` (a dialog: `Name`). Table `admin.groups.group` = `Group`, `admin.groups.members` = `Members`, Role, Scope. Row ⋯ Rename…, Delete…. Inspector: the group's members, `Add people`, and Remove on each. |
| Roles and scopes (G-16) | W1 | Primary `admin.roles.grant` = `Grant role` (a dialog: `Group`, `Role`, `Scope`). Chips by kind of scope (`Organization`, `Workspace`, `Domain product`, `Ontology`). Table Role, Group, Scope, `admin.roles.grantedBy` = `Granted by`, `admin.roles.grantedOn` = `Granted on`. Row ⋯ `admin.roles.revoke` = `Revoke…`. A change applies at the person's next request. |
| Row-level security (G-16) | W1 | Primary `admin.rls.new` = `New row filter`, a form in the inspector: Concept, Property, Group, `admin.rls.values` = `Values`, and Save. Table Concept, Property, Group, Values, Modified by, Modified. Empty: `admin.rls.empty.title` = `No row filters`; `admin.rls.empty.sentence` = `Without a row filter, a group sees every row its role allows.`; action `New row filter`. |
| Restricted properties (G-16) | W1 | Primary `admin.restricted.new` = `Restrict property`, a form in the inspector: Property, `admin.restricted.type` = `Type` (`admin.restricted.personal` = `Personal data`, `admin.restricted.confidential` = `Confidential`), `admin.restricted.groups` = `Groups that may read`, and Save. Section `admin.restricted.proposed` = `Proposed {count}` — what discovery found (US-008): Property, Concept, `admin.restricted.foundBy` = `Found by` (`Column name`, `Values`), with `admin.restricted.restrict` = `Restrict` and `Reject`. Section `admin.restricted.list` = `Restricted {count}`: Property, Concept, Type, Groups that may read, `admin.restricted.by` = `Restricted by`, `admin.restricted.on` = `Restricted on`. Each change is shown to the Owner of its domain product. The section Proposed is absent while discovery has proposed nothing, so it has no empty text. Empty list: `admin.restricted.empty.title` = `No restricted properties`; `admin.restricted.empty.sentence` = `A restricted property exists only for the groups named on it.`; action `Restrict property`. |

### 12.5 Operator's Portal (O-01)

`/operator/organizations`, `/operator/audit-log`; W0 (carried), invitation of the first Administrator W1; US-007, US-004. For the platform operator only, apart from the shell of an organization: the same header with `operator.place` = `Operator's portal` beside the product name, and a rail of its own, 120 px wide, with two items, `operator.rail.organizations` = `Organizations` and `operator.rail.audit` = `Audit log`. No other area.

- **Organizations**: primary `operator.new` = `New organization` (a dialog: `Name`; from W1 also `operator.firstAdmin` = `First administrator's email`; action `operator.create` = `Create organization`). Table `operator.column.organization` = `Organization`, `operator.column.access` = `Access` (`Enabled`, `Disabled`), `operator.column.users` = `Users`, `operator.column.workspaces` = `Workspaces` (their names; absent until the API serves them on the list of organizations, which it does not yet — the column joins with that contract item), `operator.column.created` = `Created`. Row ⋯: `operator.users` = `Users` (its primary action `platform.users.addUser` = `Add user`, decision 94), `operator.support` = `Open support session…`, `operator.rename` = `Rename…`, a divider, `operator.disable` = `Disable…` / `operator.enable` = `Enable`. The support session, its banner and its audit suffix keep the behaviour of v1, with "Ontology Builder" read as "Ontaix". Under the Reason field of Open support session, the helper `operator.support.reasonHelp` = `The Administrators of {organization} read this reason in their audit log.` (decision 90).
- Empty, the first screen of a new deployment (UX specification section 8.26): `operator.empty.title` = `No organizations`; `operator.empty.sentence` = `Create the first organization.` in wave 0, and from wave 1, with invitations, `operator.empty.sentenceInvite` = `Create the first organization, then invite its first administrator.`; action `New organization`.
- **Users of an organization**: Row ⋯ Users opens the page `/operator/organizations/{organizationId}/users`, never a dialog, as a dialog holds no table (decision 95). Breadcrumb `Organizations`, the way back; title `platform.users.title` = `Users of {organization}`; primary `platform.users.addUser` = `Add user`, secondary `platform.users.addExisting` = `Add existing account`, each a dialog. Table Name, Email, Groups, Status; row ⋯ Edit, Reset password, Disable / Enable, Remove from organization. Empty: `operator.users.empty.title` = `No users`, action `Add user`; an organization the API does not know is Not found. Organizations stays the current item of the rail. Add user is a page, `/operator/organizations/{organizationId}/users/new` (decision 96): breadcrumb Organizations › Users of {organization}; title `Add user`; fields `Name`, `Email`, `Initial password` (each `Required`), `Department`, and `Groups` as checkboxes; the password's helper `platform.user.addNote`; `Cancel` and `Add user`. What is missing reads beside its field — `platform.user.nameMissing` = `Enter a name.`, `platform.user.emailMissing` = `Enter an email.`, `platform.user.passwordMissing` = `Enter an initial password.` — as do an email that has an account (`platform.user.emailTaken`) and a refused password (the API's text); any other refusal at the top, as on New ontology (B-09).
- **Audit log**: title `operator.audit.title` = `Platform audit log`; table `governance.audit.date` = `Date`, `operator.audit.person` = `Person`, `governance.audit.event` = `Event`, `operator.column.organization` = `Organization`, `operator.audit.account` = `Account`, `operator.audit.detail` = `Detail`, in this order; `common.table.export` = `Export CSV` of the rows the list holds, as the audit log of G-17, which carries Account and Detail as columns with the same text. People are named by identifier in the entry (D-115) and resolved by the Studio for display; Detail is built from the entry's `detail`, chosen by its action, never from its sentence `what`; every value is rendered as text (decision 87).
  - **Person** reads `actor.name`, which the API resolves when the entry is read and never stores; never an email (L-062). A null `actor.name` — an erased or unknown account — reads `operator.audit.account.unresolved` = `Account {id}`, the first eight characters of `actor.accountId`; a null `actor` reads `operator.audit.person.system` = `System` only for what the platform itself does (`session_expired`, and `support_session_ended` with cause `expired`), and `—` for a sign-in refusal whose email matches no account (`sign_in_failed`, `sign_in_locked`), where nobody known acted.
  - **Account** reads `targetAccountName`, resolved the same way by the API; a null name with a `targetAccountId` reads `Account {id}`, the first eight characters of the identifier (erased, D-127, or unknown); an entry with no target account reads `—`. The Studio reads no member list to name people.
  - **Detail**, per kind of `detail`; a null `detail` reads `—`, its other columns saying everything:

  | `detail.kind` | Detail |
  |---|---|
  | `sign_in_failed` | `reason`: `operator.audit.signIn.invalidCredentials` = `Wrong email or password`; `operator.audit.signIn.noOrganization` = `No active organization` |
  | `sign_in_locked` | `state`: `operator.audit.lock.locked` = `Locked for {minutes} min`; `operator.audit.lock.refused` = `Refused during a {minutes} min lock` |
  | `password_change_failed` | `reason`: `operator.audit.password.currentIncorrect` = `Current password incorrect`; `operator.audit.password.policy` = `Password policy not met` |
  | `account_updated` | `operator.audit.detail.fields` = `Changed: {fields}`, the names of the fields joined by commas, never their values: `operator.audit.field.name` = `Name`, `operator.audit.field.department` = `Department`, `operator.audit.field.groups` = `Groups` |
  | `organization_created` | `operator.audit.detail.created` = `{name} · {mode}` |
  | `organization_renamed` | `operator.audit.detail.renamed` = `{before} → {after}` |
  | `organization_company_mode` | `{mode}`, the new mode |
  | `support_session_started` | `operator.audit.detail.support` = `Reason: {reason} · {minutes} min`; with `reason` null, once the operator was erased (L-069), `operator.audit.detail.supportErased` = `Reason erased · {minutes} min` (decision 93) |
  | `support_session_ended` | `cause`: `operator.audit.supportEnded.byOperator` = `Ended by the operator`; `operator.audit.supportEnded.expired` = `Expired`; `operator.audit.supportEnded.enteredOrganization` = `Ended to enter the organization` |
  | `organization_exited` | `cause`: `operator.audit.exit.left` = `Left`; `operator.audit.exit.signedOut` = `Signed out`; `operator.audit.exit.sessionExpired` = `Session expired`; `operator.audit.exit.accessExpired` = `Access time ended`; `operator.audit.exit.passwordChanged` = `Password changed`; `operator.audit.exit.passwordReset` = `Password reset`; `operator.audit.exit.accountDisabled` = `Account disabled`; `operator.audit.exit.organizationDisabled` = `Organization disabled`; `operator.audit.exit.sessionLimit` = `Session limit reached`; `operator.audit.exit.roleRevoked` = `Role revoked` |

  `{mode}` reads `operator.audit.mode.single` = `One ontology` or `operator.audit.mode.multiple` = `Several ontologies`. A value of `reason`, `state` or `cause` that the catalogue does not name fails the wording test; the Studio never shows the raw value.

  **Event** shows the name of its action code from the catalogue, never the code (decision 86), and a code the catalogue does not name shows `—`. One key per action code of `PlatformAuditEntry.action`:
  - `operator.audit.event.sign_in` = `Signed in`
  - `operator.audit.event.sign_in_failed` = `Sign-in failed`
  - `operator.audit.event.sign_in_locked` = `Sign-in locked`
  - `operator.audit.event.sign_out` = `Signed out`
  - `operator.audit.event.session_expired` = `Session expired`
  - `operator.audit.event.organization_chosen` = `Organization chosen`
  - `operator.audit.event.organization_entered` = `Organization entered`
  - `operator.audit.event.organization_exited` = `Organization exited`
  - `operator.audit.event.password_changed` = `Password changed`
  - `operator.audit.event.password_change_failed` = `Password change failed`
  - `operator.audit.event.password_reset` = `Password reset`
  - `operator.audit.event.support_session_started` = `Support session started`
  - `operator.audit.event.support_session_ended` = `Support session ended`
  - `operator.audit.event.organization_created` = `Organization created`
  - `operator.audit.event.organization_renamed` = `Organization renamed`
  - `operator.audit.event.organization_disabled` = `Organization disabled`
  - `operator.audit.event.organization_enabled` = `Organization enabled`
  - `operator.audit.event.organization_company_mode` = `Ontology mode changed`
  - `operator.audit.event.account_created` = `Account created`
  - `operator.audit.event.account_updated` = `Account updated`
  - `operator.audit.event.account_disabled` = `Account disabled`
  - `operator.audit.event.account_enabled` = `Account enabled`
  - `operator.audit.event.membership_added` = `Member added`
  - `operator.audit.event.membership_removed` = `Member removed`
  - `operator.audit.event.super_admin_created` = `Platform operator created`
  - `operator.audit.event.super_admin_password_set` = `Platform operator password set`

## 13. What The Pictures Add, And Where They Disagree

A picture adds no feature (`AGENTS.md` section 3). Below is what the pictures of the shell, Workspaces, Model and the wave 1 pages show that no requirement describes, and where a picture, the specification or two parts of the specification disagree. Each line is a decision for `docs/07-decisions-and-assumptions.md`; this contract already applies the outcome in its column "Contract".

### 13.1 Decisions Of This Contract

| # | Subject | Sources | Contract |
|---|---|---|---|
| 1 | Breakpoints | UX specification section 3 says 900 and 1280 px; the test plan and the review protocol test at 360, 1024 and 1440 px | Two layout breakpoints, 900 and 1280 px; the three test widths fall one in each band (section 2.9) |
| 2 | Who sees which area | Section 4 says "Builders and above" for Catalog and Monitor and lists Administrators with Workspaces; FR-WSP-25 adds only Admin portal for an Administrator | Builder, Owner, Governor and Administrator see Catalog and Monitor; Administrator sees Workspaces; Auditor sees Governance only (section 3.1) |
| 3 | The rail in wave 0 | US-001 lists eight areas; Home and Inbox have pages from W1, Apps from W3; no page ships ahead of its API | The rail shows only areas with a page in the wave; wave 0 opens on Workspaces; a person whose roles open no area sees "No area" (sections 3.2, 8.2) |
| 4 | Help in the header | Section 3 puts Help in wave 7 with US-148 (L-018); every picture shows the help icon | No Help before wave 7 |
| 5 | Zoom | Section 8.1 puts zoom in the toolbar; section 8.20 puts zoom, fit and full screen at the bottom right "as on the model"; the pictures show `100%` in the toolbar and nothing at the bottom right | One zoom control in the toolbar of every editor, a menu with Zoom in, Zoom out, Actual size, Fit and Full screen (section 5.2); UX specification section 8.20 amended in the same pull request |
| 6 | The switch Model or Process | Section 8.1 shows it only while a process is shown (W4); N114 shows it with no process | Absent until a process is shown |
| 7 | Show menu in wave 0 | Its only choice in W0 would be None | The Show menu appears in W1 with Data coverage |
| 8 | Text under a proposed cell | Section 2.1 and the renderer of v1 write "awaiting approval"; S10 writes "Proposed"; N121 writes nothing | "awaiting approval" (the renderer of v1 wins on the canvas) |
| 9 | Canvas subtitles | The subtitle lines under the canvas title and under each region are not a picture's addition: the renderer of v1 draws them (`apps/studio/src/canvas/regions.ts`, `drawCompanies` and `drawDomains`), with the words "business as a product", "pending", "v{version}" and "% bound". The pictures (N114 and the model pictures) show other words ("domain product · owners: …", "10 concepts, 1 selected") | Both lines are kept, as the renderer of v1 wins on the canvas; only their words change, in the catalogue: no tagline, "awaiting approval" for "pending", "with data" for "bound", no source count (section 10.1). The words of the pictures that the renderer does not draw ("1 selected", "proposed from {dataset}") are not built |
| 10 | Status and version | Pictures put the version inside the badge ("Draft 1.1", "Draft 0.3") | The badge holds the status; the version follows it as text (R3) |
| 11 | Colour of Draft | The pictures draw Draft in gold | Draft is neutral; gold is for what waits for a person (UX specification section 2) |
| 12 | Counts in the panel | Pictures show counts on Business logic, Connections, Tables, History; the specification gives one to Conformance only | Counts on Tables, History and Conformance only, where the number is what the section lists; none on Business logic or Connections |
| 13 | Details of an ontology | N114 lists Version, Live release, Concepts, With data, Relationships, Rules, Metrics; section 8.1 names the ontology and its domain products | Type, Status, Owner, Live release, Concepts, Relationships, With data, Modified, Modified by; Rules and Metrics from W2; no version of the ontology, which no requirement defines (versions belong to domain products and releases), neither here nor in the page header (section 10.1) |
| 14 | "Other names" | S11 and N94 write "Also called" | `Other names`, the word of section 8.1 and D-188 |
| 15 | States section | N107 orders State, Step, Value, Records; section 8.1 orders Step, State, Value, Records | Section 8.1 (W2) |
| 16 | Relationship box | N109 shows the box of v1 with its icons; section 8.1 says every form ends with Propose; section 2.2 keeps the text box with the icons to propose, to suggest and to reverse the direction | The box of v1 with its three icons; the propose icon is named `Propose` (accessible name and title), so the form ends with Propose |
| 17 | Conflict card | S10 shows Open and no Approve or Reject | The card of section 6 for every proposal; a conflict carries `Needs a Governor` and only a Governor may approve it |
| 18 | Proposal cards: what is approved | S10 adds a sentence under the title (the drafted definition); section 6 says "what changes, in one line"; D-111 says what a model drafts is approved by a click that sees it | The card and the Inbox inspector show the element's name and its drafted content in full — definition, action, type and column, table and key — under `Drafted by AI`; N121's Rename and Name buttons and "No definition yet." are not built |
| 19 | Expand | v1 lists the suggestions in its dialog; a dialog holds no list (U3) and what a model drafts arrives in Changes (D-111); accepted in US-025 | Expand asks Depth and Focus, then its suggestions arrive as open proposals in Changes, never in a dialog (US-025, FR-MOD-02) |
| 20 | Read as | v1 has a "Read as" pill in the tool row; section 13.1 of the specification gives it no place | Import and the key I open the Import page (B-08), and a dropped file opens it too; Read as lives only on its File step |
| 21 | Bar hint | Section 13.1 says the placeholder names the ontology; section 8.20 and the pictures say "Describe a change to this model" | "Describe a change to this model" |
| 22 | Empty workspace | Section 8.7 offers Knowledge and Ontology; first-day step 3 and S05 offer Data source, Knowledge and Ontology; S05 adds a description under each | The first items that exist in the wave, by name only: W0 Ontology, W1 Data source and Ontology, W2 Data source, Knowledge and Ontology; UX specification section 8.7 amended in the same pull request |
| 23 | Workspace table | Section 4.1 has a Type column and chips by type; the pictures put the type under the name and chip by family | A Type column and chips by type (section 4.1 and 8.7) |
| 24 | Workspaces list | Section 4.1 counts items of each type; N05 counts by family and adds Role | One column per type of the wave; no Role column |
| 25 | Descriptions in menus and choices | S26 (New menu), S05 (cards), S09 and N120 (Start from) add a line of explanation under each choice | Not built (R2, R5): a choice shows its name and icon |
| 26 | Statuses outside the list | Pictures show Connected, Version 1, Version 3, Bound, Partly bound, Saved, Not required, Active, Invited, Enrolled, "24 proposals" | A data source is Live, Paused or At risk; coverage words are plain text, not badges; a user's and an organization's access read Enabled or Disabled, an invitation Waiting; "Not required" rows are omitted; the version of knowledge is not a status (W2) |
| 27 | Settings values | N04 and S13 write On, Off, No; section 6 says a setting reads Enabled or Disabled | Enabled or Disabled |
| 28 | "Sample rows" | S13 and N04 use the word "sample", which section 10.1 forbids | Not built in W1; the data policy of US-006 names its settings without the word (wording for the product owner) |
| 29 | Data policy block in Scope | S13 adds Mode, Rows stored, Sample rows, Sent to language model to the Scope step | Not built: the data policy is a policy of the organization (Admin portal › Policies) |
| 30 | Figures above pages | S15 (Tables, Datasets, Queries, Restricted columns), N23 (usage of limits), S17 (Dataset, Queries, Proposals, Checked), S16 (Tables, Columns, Bound, Restricted), S23 (Version, Changes, Checks, Certified target questions) | Not built; the pages show their lists. The figures of B-11 Coverage stay: coverage is a requirement (US-034) |
| 31 | Extra actions | S17 Stop, N21 Run checks, N22 Compare now, S23 Run checks, N19 Change access, S11 Connect dataset in the concept inspector, S19 New metric and New rule in a domain product | Not built |
| 32 | Release layout | S24 puts Impact and Approvals in the inspector; section 8.4 puts four sections on the page | Four sections on the page; the inspector holds the release's facts and notes |
| 33 | Discovery's "Requested by" | N01, S18 and N74 name "Discovery" in a person field | The person who started the run (R10) |
| 34 | Profile | N88 adds an Account section (Name, Roles, Organization, Sign-in) | Not built: name and roles are in the account menu |
| 35 | First steps | S03 and S04 title the block "Get started" with "0 of 5 completed", reverse step 2 and omit Done, Next, Later and the sentence | Title "First steps"; no counter; section 8.11 order and marks (section 8.4) |
| 36 | Home | N01 adds Role to the Workspaces block and Members to the Apps block | Not built |
| 37 | Sign-in wording | S01 "Forgot password?" ends with a question mark; S02, N83, N84 and N82 add instruction sentences | No end punctuation on a link; no instruction sentences; the reset page says the same thing after the send, whatever the address (US-002) |
| 38 | Invitation | C-06 says "continue with the work account"; S35 says "Sign in with single sign-on" | "Sign in with single sign-on", one name for one action |
| 39 | Not found | N86 says the item "may have been moved to another workspace"; an item moves only inside its workspace (FR-WSP-13) | "This page does not exist, or what it showed was deleted." |
| 40 | No access in an app | N85 tells a business user about a workspace; section 10.1 keeps that word away from apps | Who can grant access is named by their role on what the person sees (W3 for apps) |
| 41 | Command menu | N91 splits Recent and Pages and binds N and Shift N | Recent mixes items and pages; no key is bound that the specification does not name |
| 42 | Operator's rail | Section 4 says the operator's portal has a wider rail; N80 draws the usual width | A rail of 120 px |
| 43 | Settings save | v1 applied each switch at once; R16 asks for a form with a primary and a secondary button; accepted in US-001 | A settings page saves with Save changes instead of applying each switch at once (US-001) |
| 44 | Notify domain owners | Section 13.1 keeps it under Features; section 4.3, G-19 and FR-ADM-01 list four switches without it | Kept under Features (no function of v1 is dropped without a line) |
| 45 | Knowledge in New ontology | B-09 puts "from knowledge" in W3; US-201 puts it in W2 | From W2, with knowledge items |
| 46 | Data source map | Section 8.20 draws a data source as a map of schemas and tables; S15 shows tables | Overview is the map; the Tables section is its list view |
| 47 | Withdrawn release | Section 6 has no status for a candidate withdrawn by Back to draft; accepted in US-040 and FR-REL-02 | The candidate goes back to draft and stays in the history with the status `Retired` and no Live date (US-040, FR-REL-02) |
| 48 | Recycle bin dates | N10 writes Purged on as a date without time | A date without time, as section 8.19 ("the date it will be purged") |
| 49 | Members columns | N09 adds Added by and Added | Added by and Added on (R10, R13) |
| 50 | Lists without the table tools | The pictures show "12 of 132" footers and no column chooser, sort or export | The Data Table of section 4.4 on every list: in wave 0 the features of v1 on the lists carried, the column chooser, the CSV export and the Workspace filter from wave 1 (US-132) |
| 51 | Workspaces panel | Section 4 puts the folders and items of a workspace in the panel; S05 and N06 list the workspaces; a panel holds at most nine entries | The panel lists the workspaces, also inside a workspace; the folders and items are in the breadcrumb and the table (section 9.3) |
| 52 | No table in a dialog | `AGENTS.md` section 3 and specification section 5: a dialog never holds a table; N107 (rename of a state) shows the impact table in a dialog, so the picture breaks the rule | The impact is shown in place — inspector, Settings page, or a block above the list — and a dialog confirms with counts only (sections 4.6, 4.12, 9.10); this covers Import definition (counts by type), the failed-check approval and Empty model |
| 53 | Panel between 900 and 1279 px | Section 3 says the panel is folded there; nothing may float over the work area | Unfolded, the panel takes its place beside the rail and pushes the work area aside; it never floats |
| 54 | Inbox count colour | The pictures draw the count in red; gold is for what waits for a person | `--human-text` with `--bg` text |
| 55 | Proposal card actions | The pictures show Approve, Reject, Approve branch and Edit side by side; P11 and section 6 allow one primary action and two secondary ones | Approve and Reject on the card; Approve branch and Edit in the card's ⋯ menu |
| 56 | What a non-owner sees in Changes | US-022 and D-088: only the Owners of what a proposal touches, or a Governor for a conflict, decide | No Approve, Reject or ⋯; one line names who approves |
| 57 | Command menu in wave 0 | Recent and Items need the record of what a person opened and a search of items (US-151, W1) | Wave 0 offers Pages and Actions; Recent, Items and Model from wave 1 |
| 58 | Deleting an ontology in wave 0 | v1 removed a company by a proposal with its impact; the recycle bin and item Settings arrive in wave 1 | In wave 0 the row menu of an ontology holds Delete…, a proposal with its impact shown in the inspector; from wave 1 Delete moves the item to the recycle bin |
| 59 | Concept without data | US-034 and S6: a concept without data reads "no data behind it" everywhere | `No data behind it` in place of a count or a share filled, never `0` or `—` (section 7) |
| 60 | Wording of the concept menu and the export | Section 8.1 writes "Grow a concept from it", "Move to a domain product…", "Empty the model", "Export the ontology"; R1 forbids articles on actions; the orchestrator, for the product owner: section 10 wins | `Grow concept`, `Move to domain product…`, `Empty model`, `Export ontology` |
| 61 | A Member in wave 0 | v1 let a Member read the canvas; Home, Inbox and Apps arrive in waves 1 and 3 | Answered by the orchestrator for the product owner: a Member has no area in wave 0 and sees "No area"; upgraded v1 organizations are told by a notice (to be logged by the orchestrator) |
| 62 | "Approve" on a model proposal | R1 asks an approval button to state its effect | Answered by the orchestrator for the product owner: model proposals keep `Approve`; the effect rule applies to the approvals of actions (wave 5) |
| 63 | A file dropped on the canvas | v1 read a dropped document at once and put its proposals in Changes; US-010 keeps capture; Read as now lives only on B-08 (decision 20) | Any file dropped on the canvas — a document or an ontology file — opens Import (B-08) on its File step with the file chosen; the person confirms there. The v1 acceptance test of US-010 for a dropped document changes accordingly |
| 64 | Command menu placeholder in wave 0 | Section 6 wrote `Search items, concepts and pages`; decision 57: a typed search of wave 0 finds pages and actions only | One key per wave, as `operator.empty.sentence`: `command.placeholderPages` = `Search pages and actions` in wave 0; `command.placeholder` = `Search items, concepts and pages` from wave 1, with Items (US-151) and Model (US-023) |
| 65 | Status of a domain product in wave 0 | G-05 listed Status in its table and inspector; the domain product of v1 (`listDomainProducts`) holds no status, and Draft, Test and Live come from its releases (US-040, US-041, W1); D-093 forbids invented data | The Status column and the Status of the inspector of G-05 join in wave 1 with the releases |
| 66 | Workspace of a domain product in wave 0 | G-05's inspector listed Workspace; the domain product of v1 names no workspace; `listCatalogDomainProducts` (W1, US-132) returns its ontology with its workspace | Workspace joins the inspector of G-05 in wave 1 |
| 67 | Modified and Modified by of a domain product in wave 0 | G-05's inspector listed them; the domain product of v1 records neither; the history of a domain product (`getDomainProductHistory`, US-023, FR-MOD-10) is served from wave 1 | Modified and Modified by join the inspector of G-05 in wave 1, read from its history |
| 68 | Definition of a concept in the Catalog | G-08 Concepts listed a Definition column; the concept of v1 holds no definition, and no operation of waves 0 and 1 serves one (`ConceptRow` has none); D-093 forbids invented data | Closed by decision 82: L-057 serves the definition of a concept from wave 0 |
| 69 | Error without a reference | Section 7 says the error state gives "this reference" to support; the API of wave 0 returns no support reference | `reference` is `null` only when the API returns none; the state then reads `state.error.sentenceNoReference` = `Nothing was changed. Try again.` with no reference line (sections 4.1, 7) |
| 70 | Audit log categories and setting changes | G-17 named chips by category without naming them; section 12.4 audits each change of a setting, which needs words of its own in the log | Four categories, each with its rule: Approvals (an entry tied to a proposal), Access (sign-in, account, membership), Settings (a setting changed), Other (the rest); a chip shows only when its category holds entries, the row only with two chips or more; a setting change reads Event `Setting changed` and Object `{setting}: {value}` (`Four-eyes approval: Enabled`), with no approval badge (section 12.3) |
| 71 | What failed, and the frame's error | Section 7 gave the error state a title and a sentence but no text for what failed; when `GET /v2/me` fails the rail has no areas to show | `state.failed` = `{page} did not load.` under the title; the frame's error page reads `state.failed.person` = `Your areas did not load.` with the header and no rail item, as the frame cannot know the areas, and Try again reads `GET /v2/me` again (sections 4.1, 7, 8.2) |
| 72 | Empty model in wave 0 | G-08 gave Empty model an `Ontology` field to choose from; the reset of wave 0 empties every ontology of the organization, as in v1 | The field is read-only and lists the ontologies emptied, labelled `Ontology` for one and `Ontologies` for several; the choice of one ontology arrives with Settings in wave 1 (section 12.1) |
| 73 | Active bar on the rail | The pairing of design system section 3.8 puts a 3 px bar on the left of the active item; inside the 64 px rail tile it touches a label as wide as the tile | On the rail the bar sits on the rail's outer edge, in the gutter outside the tile; on a panel entry it stays on the entry's left edge (sections 2.1, 2.3) |
| 74 | The operator in the audit log | The Studio of wave 0 wrote "platform super admin" beside the actor; this contract names that person the platform operator and the access a support session (sections 12.4, 12.5) | Actor reads `{actor} · support session` for an entry written in a support session, in waves 0 and 1; from W1 Subject also reads `Support session`; "super admin" is not used (section 12.3) |
| 75 | Empty audit log | G-17 had no empty text | `No entries` and `Every proposal, approval, sign-in and setting change is written here.`, no action, as the log creates nothing (section 12.3) |
| 76 | Workspaces for a Governor in wave 0 | Section 3.1 keeps Workspaces from a Governor; in wave 0 the Inbox does not exist (US-130, W1), and a Governor approves conflicts in Changes of the Model (decision 17), as v1 allowed | In wave 0 a Governor also opens Workspaces, to read the Model and approve in Changes; from wave 1, with approvals in the Inbox, Workspaces leaves the Governor's rail (section 3.1) |
| 77 | Owner and changes in B-02 in wave 0 | B-02 listed Owner, Modified and Modified by in wave 0; the API of wave 0 serves an item's `updatedAt` but not its `owner` or `updatedBy` (W1, owner groups FR-WSP-15), and a workspace serves `createdAt` (W0) and `createdBy` (W1) and no date or author of change; D-093 and section 7 forbid an invented value and a `—` for a value that exists | Owner, in the table and the item inspector, is absent until wave 1, never the creator or `—`; Modified shows from wave 0 and Modified by from wave 1 for an item; the workspace inspector shows Created (W0) and Created by (W1) in place of Modified and Modified by (section 9.3) |
| 78 | Inspector below 1280 px | Section 2.9 said the inspector opens as a sheet below 1280 px, not when | The sheet starts closed when a page opens and opens on a selection in the work area; closing it keeps the selection (section 2.9) |
| 79 | First domain product in wave 0 | B-09 put the First domain product field in wave 1; L-051 serves `firstDomainProduct.name` from wave 0 | The field `First domain product` is in the wave 0 form, required, with the helper `Every concept belongs to a domain product. More can be added in the Model.` and the error `Enter a name for the first domain product.`; Owners stay in wave 1 (section 9.9) |
| 80 | Other names in wave 0 | Section 10.1 put Other names in the concept inspector in wave 0; L-056 defers `Concept.otherNames` to wave 1, and nothing can set them before | The Other names row is absent in wave 0 and joins in wave 1 (section 10.1) |
| 81 | Origin and evidence of a proposal | The Changes card took its origin from the client; L-052 to L-054 add `draftedBy`, `evidence` and `decision`, recorded or computed by the server, with `draftedBy` and `evidence` null on proposals made before they were recorded | The origin line reads `draftedBy`: `Drafted by AI` for `model`, `Proposed by {name}` for `person`, `From {file}` for `file`; with `draftedBy` null there is no origin line, never `Drafted by AI` or `Proposed by`; with no `evidence` there is no Evidence row. The card's actions and its line on who approves read `decision`, with `You gave the first approval. Another person gives the second.` for a first approval under four-eyes (section 10.1) |
| 82 | Definition of a concept in wave 0 | Decision 68 kept the definition out for want of data; L-057 serves `Concept.definition` from wave 0, null until a proposal gives it, changed by an `edit_definition` proposal; concepts of v1 have none; `ConceptRow.definition` is W1 | The inspector head shows the definition, or `No definition` when it is null, with `Add definition` or `Edit definition` proposing `edit_definition` in place; the Changes card of `edit_definition` reads type `Definition`, the concept, Before and After in full, and `Definition removed` for a clearing; G-08 shows Definition from wave 0, read from `Concept` (W0) then `ConceptRow` (W1), a null definition as `—` (sections 10.1, 12.1) |
| 83 | Approval in a wave 0 impact, and a taken first domain product | The Studio showed `Owner` = `Owners of {ontology}` in the impact of deleting an ontology, a group that does not exist before wave 1 (FR-WSP-15); `OntologyCreate` refuses a first domain product name held by another domain of the organization, case ignored (`409 duplicate_label`), and a shorter text would let the person look for it in the workspace only | In wave 0 the impact block has no Approval part; the Changes card names who approves from `decision.approvers`. The refusal reads `A domain product named {name} exists in the organization.` beside the field (sections 9.9, 9.10) |
| 84 | Refused drafts and erased evidence | `POST /proposals/batch` refuses a draft whose record expired after seven days, does not exist or belongs to another caller, does not match its sentence, or already made a proposal (L-052); the erasure of a proposer deletes the sentence, the speaker and the file name of its evidence and marks it `erased` (L-053, D-127) | Each refusal is a line in the bar's caption that says what to do, the sentence kept in the field: `This draft has expired. Send the sentence again.`, `This draft cannot be proposed. Send the sentence again.`, `This draft no longer matches its sentence. Send the sentence again.`, and `This draft is already proposed.` with Open to Changes. Erased evidence keeps its row and reads `Erased with the personal data of its author`, on the card and in the Evidence section (sections 5.4, 10.1) |
| 85 | Deleting from the relationship box | The relationship box of v1 offers `Delete this relation`, with an article and the v1 word; section 10 of the specification asks for an action without article and V2 says relationship | `shell.link.deleteRelation` = `Delete relationship` (section 10.1) |
| 86 | Events of the platform audit log | The platform audit log of wave 0 kept the shape of v1: columns When, Who, Action, Organization, What and Result, the stored action code (`support_session_started`, `sign_in_failed`), the result in lower case (`ok`, `refused`), a lead sentence and no export; section 12.5 names Date, Person, Event, Organization and Export CSV, and section 10 of the UX specification gives one name per thing from the catalogue | The page follows section 12.5: Date, Person, Event, Organization, in this order, and Export CSV of the rows the list holds, as the audit log of G-17; no lead, no What and no Result column. Each action code of `PlatformAuditEntry.action` has one catalogue key `operator.audit.event.{code}`, worded as an event in the past (`Sign-in failed`), with "super admin" read as "platform operator" (decision 74); a code without a key shows `—`, never the code. A refused entry reads as such from its event: the codes written with `ok` false are `sign_in_failed`, `sign_in_locked`, `password_change_failed` and `session_expired`, and each is written only that way. No text of the catalogue says "super admin" (section 12.5) |
| 87 | Account and detail in the platform audit log | O-01 listed Date, Person, Event and Organization; `what` is an English sentence the Studio cannot reword; L-062 adds a structured `detail` per action and names people by identifier only (D-115) | Person reads `actor.name` and a new column `Account`, after Organization, reads `targetAccountName`, both resolved by the API at read time and never stored; a null name reads `Account {id}` (first eight characters), a null actor `System` for what the platform itself does and `—` for a sign-in refusal with an unknown email, no target `—`; the Studio reads no member list. Then the column `Detail`, one catalogue text per kind of `detail` and per value of its `reason`, `state` and `cause` — the fields changed by name never by value, `{before} → {after}`, `{name} · {mode}`, `Reason: {reason} · {minutes} min` — and `—` when `detail` is null; both carried into Export CSV (section 12.5) |
| 88 | Settings in the audit log | Decision 70 named one setting; the log holds entries for every setting key of the organization, also those that L-039 removed from the pages; L-063 gives each entry `detail` `setting_changed` with its key and value, a list setting as its count | Object reads `{setting}: {value}` from `detail`, with a catalogue name for every key of `Settings` and its value as `Enabled`, `Disabled`, an interval, a number or a count of hosts; a test fails on a key without a name; an entry mirrored from the platform log reads the Detail text of O-01 (section 12.3) |
| 89 | A definition changed under its proposal | L-059: approving an `edit_definition` whose concept's definition is no longer its `before` is refused with `409 definition_changed`; a toast would vanish while the card still offers Approve | The card keeps the proposal open and shows, under Before and After, `The definition changed after this proposal. Reject it, then propose again from the current definition.`; Approve is disabled on it, Reject stays (section 10.1) |
| 90 | The reason of a support session | The reason an operator gives to open a support session is shown to the organization's Administrators in their own audit log (L-062, L-063); the security reviewer asks that the operator be told so where the reason is typed | Under the Reason field of Open support session, the helper `The Administrators of {organization} read this reason in their audit log.` (section 12.5) |
| 91 | Focus in the proposal bar | The field of the bar carried `outline: 0` from v1, so its focus was invisible; US-001 asks every page to show where the focus is, and WCAG 2.4.7 asks a visible focus; design system section 8 lets a control draw its focus another way only if it shows it | The field opts out of the global ring inside the pill, and the pill shows the global ring (`2.5px solid var(--link)`, 2 px offset, round) through `:focus-within` while the field has the focus; the bar's buttons keep their own ring (section 5.4) |
| 92 | "Drafted by AI" after approval | NFR-PRV-05: a drafted element keeps "Drafted by AI" until a person approves it; the Evidence section kept the label alone after approval, as if the draft were still unapproved | The Changes card, which holds only open proposals, keeps `Drafted by AI`; the Evidence section adds the outcome after the origin line, `Drafted by AI · Approved {date}` (or `Rejected {date}`), from `state` and `decidedAt`; the approver's name joins when the API serves it (section 10.1) |
| 93 | An erased operator's reason | L-069: `SupportSessionStartedDetail.reason` is null once the operator who typed it is erased; the minutes stay | O-01 Detail and the mirrored G-17 Object read `Reason erased · {minutes} min`, never `Reason:` with nothing after it (sections 12.3, 12.5) |
| 94 | Add user | The operator's users list read `+ Add a user`; R1 asks an action with no sign and no article | `platform.users.addUser` = `Add user`; `admin.companies.add` (`+ Add a company`) is used by no component and shown on no page, so it takes no text and leaves the catalogue (section 12.5) |
| 95 | The users of an organization | The operator's Users opened as a large dialog holding the table of the organization's accounts; `AGENTS.md` section 3 says a dialog never holds a table, and section 12.5 named only the row item `Users` | A page of the operator's portal, `/operator/organizations/{organizationId}/users`, with the breadcrumb back to Organizations, Add user and Add existing account in its header, the table and its row actions, and its states; `operator.users.empty.title` = `No users` with Add user (section 12.5) |
| 96 | Add user | The operator's Add user was a dialog of five fields (Name, Email, Department, Initial password, Groups); a dialog holds three fields or fewer, and a longer form is a page | A page, `/operator/organizations/{organizationId}/users/new`, with the way back to the users, the five fields, Cancel and Add user, field errors beside the fields and a refusal at the top, as New ontology (B-09); `Department` loses `(optional)`, the required fields being marked `Required` (section 12.5) |
| 97 | Ontology names at low zoom (its 28% threshold superseded by decision 106) | The renderer of v1 scales the name of an ontology and its subtitle with the canvas, so below 28% they vanish and the frame Fit gives to several ontologies names none of them; the renderer is carried, not redesigned (`AGENTS.md` section 3) | Below 28% the name and the subtitle are drawn at a fixed screen size, 13.5 px and 9.9 px; at 28% and above nothing changes; no cell, hull, region or relationship changes shape (section 10.1) |
| 98 | Empty model among several ontologies | The empty state of B-10 is centred on the canvas; with several ontologies shown it covers their names and subtitles, which decision 97 keeps readable, and at 360 px it hides them all | With one ontology the block stays centred; with several, it docks at the bottom centre of the canvas, 16 px above the proposal bar and as wide as the bar, at every width, so it never covers a region's title (section 10.1) |
| 99 | Events of the audit log (superseded by decision 100, which names every kind and the action of mirrored entries; the open points below are answered there) | G-17's Event showed the entry's stored `kind` (`concept`, `platform`); section 10 of the UX specification gives one name per thing from the catalogue; `AuditEntryV1.kind` is a free string (a proposal type, `setting`, `platform`, `auth` and about twenty more the API writes), and an entry mirrored from the platform log carries no action when its `detail` is null | Event reads a decision by its proposal type in the words of the Changes card, `Proposal` for a type without one, with its badge; `Setting changed` for a setting (decision 70); a mirrored entry with a `detail` the O-01 event of `detail.kind`; any other entry `—`, never the kind. Open for the architect: an `action` on mirrored entries, so that one without a `detail` can be named; open for the product owner: names for the other kinds of `AuditEntryV1.kind`, which then join this line (section 12.3) |
| 100 | Events of the organization's audit log | G-17's Event column named setting changes only; L-102 makes `AuditEntryV1.kind` an enumeration of every kind the API writes, with `action` for the entries mirrored from the platform log | One catalogue name per kind in V2 words (ontology for company, relationship for relation, property for attr), the v1-only kinds named as what they recorded; a decision on a proposal reads `{type} proposal` with the badge `Approved` or `Rejected` from `ok`; `auth` and `platform` read the O-01 name of their `action`, `—` when it is null, so each `operator.audit.event.*` name is shared by O-01 and G-17 and is written in V2 words: `organization_company_mode` reads `Ontology mode changed`, and the codes `super_admin_*` read `Platform operator …` (sections 12.3, 12.5) |
| 101 | Deleting a relationship from the inspector | US-020/C7: a row of the Relationships section opens its form in place; the form listed Propose and Cancel only, while the relationship box of the canvas offers `Delete relationship` (decision 85) | The form of an existing relationship also holds `Delete relationship`, secondary, in `--danger`, at the left of its foot, apart from Propose and Cancel; it proposes the deletion, as the box does, and nothing changes before an Owner approves (section 10.1) |
| 102 | The name of an empty ontology | With no root cell (US-025/C3) the renderer draws an ontology's name from its region, so an ontology with no concepts showed no name on the canvas | An ontology with no concepts keeps its name and subtitle at the centre of its place, under decision 106 (readable at any zoom, inside the canvas) and never under the docked block of decision 98; no cell, hull or region is drawn for it (section 10.1) |
| 103 | Changing and removing a property | US-020/C7: a click on a property row opens its form to change or remove it, each a proposal; L-103 adds `edit_property` and `remove_property` with `PropertyChange` (`before`, `after`), `409 property_changed` at approval and `409 property_in_use` with its uses | The form of an existing property holds Name, Type editable for a declared property only (read-only for a read or taught one), Propose, Cancel, and `Remove property` secondary in `--danger` at the left; `property_in_use` stays in the form with `{property} is in use and cannot change yet.` and its uses; the card shows Before and After of name and type, or `Property removed`; `property_changed` reads `The property changed after this proposal. Reject it, then propose again from the current property.` with Approve disabled, as decision 89; a name in use on the concept reads `A property named {name} exists on {concept}.` beside Name, and the type `ref` of a read property reads `Reference` (section 10.1) |
| 104 | The tip of a growing relationship | The renderer of v1 drew a soft radial-gradient dot at a relationship's tip while it grows and when its concepts are too close for an arrow head; the UX reviewer rules it a glow; the owner's do-not rules of UX specification section 2.2 outrank carrying the renderer of v1 unchanged | No end mark while a relationship grows, the stroke's gradient showing its direction, and none when the concepts are too close for an arrow head; nothing else of the renderer changes (section 10.1) |
| 105 | No domain product owner in wave 0, and the OCR page cap | L-108: no owner field on a domain product in wave 0 (US-020/C6), owner groups arriving in W1; the subtitle of v1's renderer, G-05 and the inspector named an owner. L-107: a document that would pass the monthly OCR page cap is refused whole | In W0 the domain product form holds Name and Colour; no owner is shown — the canvas subtitle reads `version {version} · {n} concepts` (`canvas.domain.subVersion`), G-05's Owner column and inspector row and the ontology's Owner are absent, never `—`, as decision 77 for B-02; `Change owners…` joins the ⋯ menu in W1. B-08 keeps the refused document chosen with `{file} was not read: this month's pages for text recognition are used up. Ask an administrator to raise the limit.` and Import disabled for it (sections 10.1, 10.2, 12.1) |
| 106 | Ontology names at every zoom | Decision 97 fixed the size of an ontology's name and subtitle below 28% zoom only; issue #259 sets the same floor at every zoom | The name and subtitle are never drawn under 13.5 px and 9.9 px on screen, at any zoom; above those sizes they scale with the canvas as in v1; no cell, hull, region or relationship changes. Supersedes the 28% threshold of decision 97 (section 10.1) |
| 107 | A failed import | US-010/C4, FR-CAP-13, #270. A server message can contain information about the service or the contents of a file. | B-08 and the Model use catalogue reasons. Unsupported format, file limits, invalid file, access, disabled import, busy service, hourly limit, expired import, unavailable text recognition and the monthly cap each have their own message. Otherwise ask the person to try again. Never include a server title, detail or exception. Cancel ends the pending choice. The final caption retains the monthly model limit when the reading continued by rules (section 10.2). |
| 108 | Domain product titles at low zoom | At 39% zoom the domain title disappeared. At 43% it was under 6 px (#266, B-10). | Below 100%, draw the title and subtitle at 12.5 and 10.5 px on screen, with 15 px between baselines. Keep the pair over its region with an 8 px side inset where it fits. Leave at least 32 px between the domain and ontology subtitle baselines. Reserve ontology names first, then the focused domain, then other domains in order. If a pair cannot fit, keep the title where clear. Never bring a region outside the view to the edge. Keep the existing layout from 100% up. Cells, hulls and links stay in place. |
| 109 | A bulk decision in Changes | An outdated definition or property can leave Approve all enabled even when every Approve button is disabled. A partial result could read as complete. | Approve all requires a ready card the person may approve in bulk, excluding known stale changes and model resets. Keep Reject all available for rejectable cards. A partial or empty result uses Changes with the count approved or rejected. When an approval also rejects dependent proposals, show both visible counts. Each rejection counts once. Use the complete message only for a positive unmixed result with none remaining. |
| 110 | A queue larger than one page in Changes | A refresh after a decision could hide proposals still included in a bulk action. | Keep every visible open proposal in the list. Disable both bulk actions during a refresh. On failure, replace the list with Changes did not load and Retry, and hide the stale tab count. Reject all names the number the person may decide. If the list refreshes during confirmation, ask the person to review it again. |
| 111 | Profile for a Member whose roles open no area | The account menu offered Profile, but the No access page prevented a Member from changing their password. | After the account loads, open C-05 at `/profile` from the account menu or a direct link. Keep the rail empty for that Member and show C-04 at the root and area addresses. |
| 112 | Keyboard focus in the full-screen inspector | Focus could stay on a control hidden behind the sheet, and Tab skipped the inactive Model tab. | Below 900 px, focus Close inspector on opening. Keep Tab and Shift+Tab in the sheet. Close or Escape returns focus to the opener and keeps the selection. A menu or dialog above the sheet handles its keys first. At all widths Left and Right cycle between Details and Changes. Home and End take the first and last tab. |
| 113 | Changes in another session | A second person can change the list after it appears in Studio and before the server decides. | Approve all and Reject all send the complete visible list as reviewed. If the server refuses a changed list, show `The list has changed. Review the changes again.` and refresh the cards. Require a new click and a new confirmation for Reject all. Never resubmit the decision on a conflict. Announce new toasts in a polite live region even with the history closed. |

### 13.2 Questions For The Product Owner

The three questions of the first version of this contract are answered in decisions 60 to 62; decisions 4, 19, 43 and 47 go to the product owner through the orchestrator. None open: decision 68 is closed by decision 82.

## 14. Screenshot Scenes

The scenes of waves 0 and 1, each at 360, 1024 and 1440 px. Each is built through the product from an empty organization on the reference data (test plan section 3).

| Page | Scenes |
|---|---|
| Shell | `shell-account-menu`, `shell-command-menu-actions`, `shell-command-menu-results`, `shell-command-menu-empty`, W1 `shell-command-menu-recent`, `shell-inspector-folded`, `shell-panel-folded`, `shell-toast` |
| C-01, C-02, C-03, C-06 | `C-01-ready`, `C-01-refused`, `C-01-new-password`, `C-01-forgot`, `C-01-forgot-sent` (W1), `C-02-setup`, `C-02-recovery-codes`, `C-02-code` (W1), `C-03-ready`, `C-06-ready`, `C-06-expired` (W1) |
| C-04 | `C-04-no-permission`, `C-04-no-area`, `C-04-not-found`, `C-04-error` |
| C-05 | `C-05-ready`, `C-05-two-step` (W1) |
| H-01 (W1) | `H-01-first-steps`, `H-01-ready`, `H-01-member-empty`, `H-01-loading`, `H-01-partial` |
| G-02 (W1) | `G-02-empty`, `G-02-ready-proposal`, `G-02-ready-connection` |
| B-01 (W1) | `B-01-empty`, `B-01-ready`, `B-01-new-workspace` |
| B-02 | `B-02-empty`, `B-02-ready`, `B-02-new-menu`, `B-02-item-selected`, `B-02-loading`, `B-02-error`, `B-02-no-permission`, `B-02-delete-impact`; W1 `B-02-folder`, `B-02-folder-empty`, `B-02-everything`, `B-02-filtered-empty`, `B-02-delete-refused`, `B-03-ready`, `B-04-ready`, `B-62-ready` |
| B-06, B-07 (W1) | `B-06-ready`, `B-06-no-builders`, `B-06-no-permission`, `B-07-ready`, `B-07-empty`, `B-07-delete-for-good` |
| B-09 | `B-09-ready`, `B-09-file`; W1 `B-09-dataset`, `B-09-no-dataset` |
| B-10 | `B-10-empty`, `B-10-ready`, `B-10-concept-selected`, `B-10-concept-card`, `B-10-concept-menu`, `B-10-property-form`, `B-10-changes`, `B-10-changes-empty`, `B-10-changes-not-owner`, `B-10-relationship-box`, `B-10-delete-impact`, `B-10-several-ontologies`, `B-10-domains-menu`, `B-10-legend`, `B-10-selection`, `B-10-export`, `B-10-loading`, `B-10-language-model-unavailable`; W1 `B-10-coverage`, `B-10-plus-menu`, `B-10-rename-impact`, `B-10-list` |
| B-08 | `B-08-file`, `B-08-read-as`, `B-08-failed`, `B-08-ocr-cap`; W1 `B-08-mapping`, `B-08-nothing-changed` |
| B-11, B-12 (W1) | `B-11-empty`, `B-11-proposals`, `B-11-no-proposals`, `B-11-bindings`, `B-11-no-bindings`, `B-11-coverage`, `B-11-datasets`, `B-11-ack-failed-check`, `B-12-running`, `B-12-passed` |
| B-17, B-18 (W1) | `B-17-ready`, `B-17-empty`, `B-18-in-test`, `B-18-blocked`, `B-18-live`, `B-18-roll-back`, `B-18-compare` |
| B-19, B-60 (W1) | `B-19-ready`, `B-19-connect`, `B-60-ready`, `B-60-delete-refused` |
| B-30 to B-33 (W1) | `B-30-connection`, `B-30-connection-tested`, `B-30-write-warning`, `B-30-scope`, `B-30-limits`, `B-31-overview`, `B-31-tables`, `B-31-checks`, `B-31-drift`, `B-31-limits`, `B-31-paused`, `B-31-unavailable`, `B-32-ready`, `B-32-no-source`, `B-33-tables`, `B-33-column-selected`, `B-33-history`, `B-33-empty` |
| G-04 to G-09 | W0 `G-05-ready`, `G-08-concepts`, `G-08-relationships`, `G-08-empty-model`; W1 `G-04-items`, `G-04-connection-map`, `G-07-empty`, `G-07-ready`, `G-09-bindings`, `G-09-quality` |
| G-15, G-01, G-06, G-17 | W0 `G-15-ready`, `G-15-no-call`, `G-01-ready`, `G-17-ready`; W1 `G-01-risks`, `G-01-no-risk`, `G-06-ready`, `G-06-empty`, `G-17-verified` |
| G-16, G-19 | W0 `G-19-organization`, `G-19-policies`; W1 `G-16-users`, `G-16-invite`, `G-16-groups`, `G-16-roles`, `G-16-row-level-security`, `G-16-row-level-security-empty`, `G-16-restricted-properties`, `G-16-restricted-properties-empty`, `G-19-single-sign-on`, `G-19-data-processing` |
| O-01 | `O-01-empty`, `O-01-organizations`, `O-01-audit-log`; W1 `O-01-new-organization` |

The scenes of v1 that stay (`teachbar.spec.ts`, the canvas scenes of `scenes.spec.ts`) are taken again inside the new layout and renamed under B-10; the admin and brain scenes of v1 leave with the admin overlay and the demo.

## 15. Later Waves

This contract covers waves 0 and 1. These join it, each in the pull request of its wave, with their pages, states, texts and scenes: Knowledge (B-20 to B-25), Conformance (B-27), Business logic, Rule and Metric (B-14 to B-16), states and transitions on the model (W2); Apps and the pages of an app (U-01 to U-11), App (B-50, B-51), the first-day script, Request access (W3); Process (B-70, B-71), Agent (B-40, B-41), the switch Model or Process, Monitor › Agents (W4); Action (B-80, B-81), approvals (U-06, U-07, G-12), Channels (W5); Git integration (B-61), Recommendations, Value, Evidence packs, personal agents (W6); Provisioning, erasure, the privacy notice and the terms of use, Help with its menu in the header and Contact support (US-148) (W7); Dataflow (B-34, B-35, W9).
