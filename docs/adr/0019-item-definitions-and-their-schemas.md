# ADR 0019: Item Definitions and Their Schemas

Status: Accepted, 2026-12-17.
Requirements: FR-WSP-20, FR-WSP-21, FR-WSP-11, NFR-PRT-03, NFR-PRT-05, NFR-PRT-06.
Decisions: D-140, D-147, D-148, D-151.

## Context

An item must be portable between environments and clients, and nothing specific to a client may live in code (NFR-PRT-06). The owner asked for items "coded in JSON like Data Factory"; D-147 generalises it: one definition per item. The editor, the API, export, import and the Git integration must all read and write the same document.

## Decision

### One Document per Item

Every item has one definition: a JSON document with a published, versioned schema (FR-WSP-20). Saving an item writes its definition, validated against the schema of its type, with its version and hash (architecture section 6.6b). `item_definition` holds, per item and version, the JSON document, its schema version and its hash.

### One Schema per Type and Major Version

- One JSON Schema (draft 2020-12) per item type and major version, at `contracts/definitions/<type>.v<N>.schema.json`, with `$id` `urn:ontaix:definition:<type>:v<N>`.
- A document carries `itemType` and `schemaVersion`, an integer.
- Schemas are closed: no unknown property. Any change of a schema is therefore a new version, and the product keeps reading every version it published.
- The API publishes the schemas at `GET /v2/definition-schemas`.
- Wave 0 publishes ontology v1 and dataset v1; each later type arrives in the wave that builds it (architecture section 15).

### What a Definition Holds

- Elements inside a definition are named by keys local to the document, never by a database identifier.
- Another item is named by its name, never by an identifier.
- A definition holds no client row, no credential, no identifier of an organization, no group and no person (FR-WSP-20).
- Meaning never names a table: rules, metrics, processes, contracts and actions name concepts, properties and states; bindings alone name tables and columns (NFR-PRT-05, D-148).
- The ontology definition holds its bindings, to dataset tables by dataset name.

### Export and Import

Export writes the definitions of one item, or of one domain product and the items connected to it, to a file described by `contracts/definitions/export.v1.schema.json`. Export drops bindings and connections (FR-WSP-21). Import validates each document and creates the items as drafts in a workspace. It refuses a document whose schema version is unknown (`definition_schema_unknown`) or that does not validate (`definition_invalid`), with the reason.

```mermaid
flowchart LR
  ed[Editor] --> api[API]
  api --> def[(item_definition: document, schema version, hash)]
  def --> exp[Export file]
  exp --> imp[Import: validate, create drafts]
  def --> git[Git sync, ADR 0022]
```

## Consequences

- A domain product exported and imported into an empty workspace, then bound to the same data, passes the same tests (test plan section 4, suite Definitions).
- A client that changes a system changes its bindings and nothing else (NFR-PRT-05).
- A schema change is a contract change: it goes through the architect and a line in `docs/07`.

## Open Points

- A definition holds no group and no person. Yet an agent contract holds an owner group and an approval group (FR-AGT-02), an action holds the groups that may request it (FR-ACT-04), and an app holds its audience (FR-APP-02). The kit does not say where these parts live when the definition cannot hold them (a separate access record of the item, or names resolved on import).
- Architecture section 5 lists only "no row, no credential, no organization identifier" for `item_definition`; FR-WSP-20 and the contracts add groups and persons. The architecture should say the same.
