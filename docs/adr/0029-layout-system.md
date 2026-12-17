# ADR 0029: Layout System

Status: Proposed, 2026-12-17. Waits for the review of the UX designer, with whom it is written (architecture section 15); `docs/03-ux-specification.md` is the contract and wins where this ADR differs.
Requirements: FR-WSP-25, FR-WSP-19, FR-USE-08, FR-USE-10, NFR-UXA-01, NFR-UXA-02, NFR-UXA-04.
Decisions: D-009, D-044, D-087, D-102, D-140, D-156, D-172, A-054.

## Context

v1's Studio used a floating drawer, panels, cards and long dialogs. The owner's rule is that nobody gets lost between windows and boxes (D-009). V2 has one shell for everyone, with eight areas shown by role, and no switch between interfaces (D-156). Colours, fonts, shape, motion, the canvas and the proposal bar of v1 are unchanged (D-009, v1 ADR 0019).

## Decision

### Fixed Regions

`apps/studio` is restructured to one layout (UX specification section 3):

```mermaid
flowchart LR
  subgraph shell [Shell]
    h[Header: Ontaix, search, help, person]
    r[Rail: areas by role] --- p[Panel: second level] --- w[Work area: one page] --- i[Inspector: what is selected]
  end
```

- **Header**: the product name, a search field that opens the command menu, Help, the person's menu. No role, environment or version in the header.
- **Rail**: Home, Inbox, Workspaces, Catalog, Apps, Monitor, Governance; Admin portal at the bottom. An area the person may not open is absent. A Member sees Home, Inbox and Apps; a Builder adds Workspaces, Catalog and Monitor; an Owner, a Governor and an Auditor add Governance; an Administrator adds Admin portal (D-156). The rail never folds.
- **Panel**: the second level of the area, or the sections of an item or an app. It changes only when the person enters or leaves an area, an item or an app.
- **Work area**: one page at a time, with a header (title, status, at most one primary action).
- **Inspector**: docked, resizable, foldable; never covers the work area at 1280 px and above; at most three tabs.

### What May Float

The proposal bar, menus and popovers, the card of a concept, the two small boxes of the canvas, and toasts. Nothing else: never two inspectors, a dialog over a dialog, a panel over the canvas or a movable window.

### Surfaces

A panel for a quick look, a page for a long job, a dialog only to confirm or for three fields or fewer (UX specification section 5). Creation pages are full pages, without a review step (D-044, D-087). Every item has one editor on one pattern: the item as a picture, one inspector, one bar (FR-WSP-19, D-140).

### Breakpoints

1280 px and above: four regions. 900 to 1279 px: the panel folded, the inspector as a sheet. Below 900 px: one region at a time, the rail as a bottom bar (FR-USE-08).

### Motion

Animations have one switch, in the Admin portal; the device setting "reduce motion" is still followed (D-172).

## Consequences

- The shell and the editor pattern are built as shared components in wave 0 (delivery plan, W0).
- The screenshot suite checks at every scene that nothing floats but what is allowed (test plan section 4, suite Design system).
- The names of the areas and of Home are held in one place in the code, so a change of name is one change (A-054).
