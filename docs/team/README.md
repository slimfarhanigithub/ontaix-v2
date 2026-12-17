# The Team

One definition per role of `docs/06-delivery-plan.md` section 2. Reviewers never author what they review.

| Role | Area | Can block |
|---|---|---|
| [Orchestrator and technical lead](orchestrator.md) | The plan, the merge queue, the gates, `docs/reports/`. | Yes: any merge. |
| [Product owner](product-owner.md) | `docs/01-product-requirements.md`, `docs/02-user-stories.md`. | Yes: a story that does not meet its criteria. |
| [UX designer](ux-designer.md) | `docs/03-ux-specification.md`, `docs/ui-contract.md`, the design tokens. | No. |
| [UX reviewer](ux-reviewer.md) | Usability of every screen. | Yes: any screen. |
| [Architect](architect.md) | `contracts/`, `docs/adr/`. | Yes: any contract change. |
| [Back end: structure, model and releases](backend-structure.md) | `apps/api`: workspaces, model, proposals, releases, definitions, catalog. | No. |
| [Back end: data](backend-data.md) | `apps/dataplane`, `packages/policy`, `packages/connectors`, `apps/api` data. | No. |
| [Back end: meaning](backend-meaning.md) | `apps/api` meaning, `packages/compiler`. | No. |
| [Back end: knowledge and capture](backend-knowledge.md) | `apps/api` knowledge and capture. | No. |
| [Back end: ask and apps](backend-ask-apps.md) | `apps/api` ask and apps; `packages/engine`. | No. |
| [Back end: agents and actions](backend-agents.md) | `apps/gateway`, `apps/api` agents and actions. | No. |
| [Back end: improvement](backend-improvement.md) | `apps/api` recommendations and value. | No. |
| [Front end: Workspaces](frontend-workspaces.md) | `apps/studio` workspaces. | No. |
| [Front end: Apps, Home and Inbox](frontend-apps.md) | `apps/studio` apps, Home and Inbox. | No. |
| [Front end: Catalog, Monitor, Governance, Admin portal](frontend-organization.md) | `apps/studio` organization areas. | No. |
| [QA](qa.md) | `tests/`. | Yes: any merge. |
| [Security reviewer](security-reviewer.md) | `docs/security/`. | Yes: any merge. |
| [Platform](platform.md) | `infra/`, `deploy/`, CI. | Yes: a deployment. |
| [Technical writer](technical-writer.md) | Help articles, runbooks, release notes. | No. |
