# ADR 0017: Restricted Properties and the Scope Fingerprint of Stored Results

Status: Accepted, 2026-12-17.
Requirements: FR-DAT-13, FR-DAT-21, FR-DST-06, FR-MET-08, FR-ASK-05, FR-APP-06, FR-WSP-24, FR-PAG-04, S3.
Decisions: D-058, D-112, D-113, D-114, D-118.

## Context

Row-level security hides rows, not columns. Some properties hold personal or confidential data and must not exist for people outside named groups; Power BI's object-level security hides secured tables and columns as if they did not exist (D-118; https://learn.microsoft.com/power-bi/enterprise/service-admin-ols, as cited in docs/07 D-118). A certified metric that is stored and still current is served without a query (D-058), which could serve the figure of one plant to a person who may see another plant only (D-112).

## Decision

### Restricted Properties

`property_restriction` marks a property as personal data or as confidential and lists the groups that may read it (architecture section 5, group Scopes). An Administrator sets it; each change is audited and shown to the Owner of its domain product (FR-DAT-21). Restrictions and row filters (`row_filter`) are defined on concepts and properties, so they apply to every query whatever dataset it reads (FR-DST-06).

For anyone outside the named groups the property does not exist, on every read path: the model of an app, answers, records, exports (including the OWL export, FR-WSP-24), stored results, gateway results, the messages of personal agents, and every prompt. A metric or a rule that uses it is refused to that group with its reason. Step 4 of the query pipeline removes it; a statement that needs it is refused in business words (ADR 0010).

Discovery proposes the mark for columns that look like personal data; a person decides. Until the Administrator decides, the profile of such a column is withheld from language models (FR-DAT-21).

### Scope Fingerprint

The scope fingerprint of a caller is a hash of its row filter predicates and of the restricted properties it may read (architecture section 5). It keys every stored result.

A metric result stores value, parameters, release, data time, scope fingerprint, query hash and the count of records excluded (architecture section 5, group Metrics). A rule count is stored the same way (architecture section 8). A stored value that is still current is served without a query, only to a caller with the same fingerprint (FR-MET-08). Two people with different row filters never share a stored value.

```mermaid
flowchart LR
  q[Request for a metric value] --> fp[Compute caller's scope fingerprint]
  fp --> hit{Stored, current, same parameters, release and fingerprint?}
  hit -->|yes| serve[Serve stored value with its data time]
  hit -->|no| run[Run through the data plane; store with fingerprint]
```

### Looking at Someone Else's Result

Whatever shows one person's result to another runs again with the rights of the one who looks, never wider:

- Preview as a member applies the member's rights and row filter on top of the Builder's own (D-113, ADR 0005).
- A flag keeps the question, the reason, the mark, the release and the query hash, never rows; the Owner sees the answer computed again with the Owner's own rights (D-114, FR-ASK-05).

## Consequences

- A change of row filter or of protection changes the fingerprint, so it takes effect at the next request (test plan section 4, suite Stored results).
- Stored results are partitioned by scope: the cache hit rate falls as row filters multiply. That is the price of the rule.
- The gate suite "Restricted properties" checks every read path and every prompt.
