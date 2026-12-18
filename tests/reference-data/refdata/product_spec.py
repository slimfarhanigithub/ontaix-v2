"""What the tests create through the product (test plan section 3.2), and what waits for a later wave.

Nothing here is seeded into the product: every automated run starts from a product that holds no
organization and creates these items through the product's own interface. The truth file states
them so that a test knows what to create and what it must then find.
"""

from __future__ import annotations

from refdata.knowledge_material import KNOWLEDGE_ITEM

WORKSPACES = [
    {
        "name": "Operations",
        "folders": [
            {"path": "Procurement"},
            {"path": "Procurement/Suppliers"},
            {"path": "Data platform"},
            {"path": "Quality"},
        ],
    },
    {"name": "Finance", "folders": []},
    {"name": "Independent check", "folders": []},
]

# type, name, workspace, folder ("" = top level), and what it is made from.
ITEMS = [
    {
        "type": "knowledge",
        "name": "Purchase-to-pay workshop",
        "workspace": "Operations",
        "folder": "Procurement",
        "topic": KNOWLEDGE_ITEM["topic"],
        "content": "two workshop transcripts and three documents (knowledge.files); the second transcript is added "
        "in a second upload",
    },
    {"type": "data_source", "name": "ERP", "workspace": "Operations", "folder": "Data platform", "source": "erp"},
    {"type": "data_source", "name": "Warehouse", "workspace": "Operations", "folder": "Data platform", "source": "wms"},
    {
        "type": "data_source",
        "name": "Contracts",
        "workspace": "Operations",
        "folder": "Procurement/Suppliers",
        "source": "contracts",
    },
    {
        "type": "dataset",
        "name": "ERP purchasing",
        "workspace": "Operations",
        "folder": "Data platform",
        "data_source": "ERP",
        "schemas": ["purchasing", "logistics", "masterdata"],
    },
    {
        "type": "dataset",
        "name": "Warehouse receipts",
        "workspace": "Operations",
        "folder": "Quality",
        "data_source": "Warehouse",
        "tables": ["lager", "artikel", "lagerbestand", "wareneingang", "wareneingang_position", "warenausgang"],
    },
    {
        "type": "dataset",
        "name": "Supplier contracts",
        "workspace": "Operations",
        "folder": "Procurement/Suppliers",
        "data_source": "Contracts",
        "files": ["supplier_contracts.parquet", "price_lists/*.csv"],
    },
    {
        "type": "ontology",
        "name": "Operations",
        "workspace": "Operations",
        "folder": "",
        "domain_products": ["Supply chain", "Logistics", "Quality"],
    },
    {
        "type": "process",
        "name": "Purchase to delivery",
        "workspace": "Operations",
        "folder": "Procurement",
        "concept": "Purchase order",
    },
    {"type": "app", "name": "Supply chain", "workspace": "Operations", "folder": ""},
    {"type": "app", "name": "Procure to pay", "workspace": "Operations", "folder": "Procurement"},
    {"type": "data_source", "name": "Finance system", "workspace": "Finance", "folder": "", "source": "fin"},
    {
        "type": "dataset",
        "name": "Finance ledger",
        "workspace": "Finance",
        "folder": "",
        "data_source": "Finance system",
        "schemas": ["dbo"],
    },
    {"type": "ontology", "name": "Finance", "workspace": "Finance", "folder": "", "domain_products": ["Finance"]},
    {"type": "process", "name": "Invoice to payment", "workspace": "Finance", "folder": "", "concept": "Invoice"},
    {"type": "app", "name": "Finance", "workspace": "Finance", "folder": ""},
    {"type": "data_source", "name": "TPC-H", "workspace": "Independent check", "folder": "", "source": "tpch"},
    {
        "type": "dataset",
        "name": "TPC-H orders",
        "workspace": "Independent check",
        "folder": "",
        "data_source": "TPC-H",
        "schemas": ["public"],
    },
    {
        "type": "ontology",
        "name": "TPC-H",
        "workspace": "Independent check",
        "folder": "",
        "domain_products": ["Orders"],
    },
    {"type": "app", "name": "Mixed check", "workspace": "Independent check", "folder": ""},
]

# from (the item that uses), to (the item used), status, and the access it must not give when not approved.
CONNECTIONS = [
    {"from": "Operations/Operations", "to": "Operations/Purchase-to-pay workshop", "status": "approved"},
    {
        "from": "Finance/Finance",
        "to": "Operations/Purchase-to-pay workshop",
        "status": "approved",
        "note": "one knowledge, two ontologies, across workspaces",
    },
    {"from": "Operations/Operations", "to": "Operations/ERP purchasing", "status": "approved"},
    {"from": "Operations/Operations", "to": "Operations/Warehouse receipts", "status": "approved"},
    {"from": "Operations/Operations", "to": "Operations/Supplier contracts", "status": "approved"},
    {"from": "Finance/Finance", "to": "Finance/Finance ledger", "status": "approved"},
    {
        "from": "Finance/Finance",
        "to": "Operations/Operations",
        "status": "approved",
        "note": "reuse by reference of Supplier and Purchase order",
    },
    {"from": "Independent check/TPC-H", "to": "Independent check/TPC-H orders", "status": "approved"},
    {"from": "Operations/Supply chain", "to": "Operations/Operations", "status": "approved"},
    {"from": "Finance/Finance", "to": "Finance/Finance", "status": "approved", "kind": "app on ontology"},
    {"from": "Operations/Procure to pay", "to": "Operations/Operations", "status": "approved"},
    {"from": "Operations/Procure to pay", "to": "Finance/Finance", "status": "approved", "kind": "app on ontology"},
    {"from": "Independent check/Mixed check", "to": "Operations/Operations", "status": "approved"},
    {"from": "Independent check/Mixed check", "to": "Independent check/TPC-H", "status": "approved"},
    {
        "from": "Finance/Finance",
        "to": "Operations/Warehouse receipts",
        "status": "requested",
        "must_not_give": "no read of wms through the Finance ontology or its app while the request waits",
    },
    {
        "from": "Independent check/TPC-H",
        "to": "Operations/ERP purchasing",
        "status": "refused",
        "must_not_give": "no read of erp through the TPC-H ontology or the app Mixed check",
    },
    {
        "from": "Finance/Finance",
        "to": "Operations/Supplier contracts",
        "status": "removed",
        "must_not_give": "no read of the contracts files through Finance after the removal",
    },
]

GROUPS = [
    {"name": "Buyers", "row_filter": {"concept": "Plant", "property": "Code", "values": "all plants"}},
    {
        "name": "Logistics planners",
        "row_filter": {"concept": "Plant", "property": "Code", "values": "the plant of the member"},
    },
    {"name": "Controllers", "row_filter": None},
    {"name": "Procurement leads", "row_filter": None},
    {"name": "Testers", "row_filter": None},
]

APPS = [
    {
        "name": "Supply chain",
        "workspace": "Operations",
        "audience": ["Buyers", "Logistics planners"],
        "ontologies": ["Operations"],
        "drafted_answers": False,
    },
    {
        "name": "Procure to pay",
        "workspace": "Operations",
        "audience": ["Buyers", "Controllers"],
        "ontologies": ["Operations", "Finance"],
        "drafted_answers": True,
    },
    {
        "name": "Finance",
        "workspace": "Finance",
        "audience": ["Controllers"],
        "ontologies": ["Finance"],
        "drafted_answers": False,
    },
    {
        "name": "Mixed check",
        "workspace": "Independent check",
        "audience": ["Testers"],
        "ontologies": ["Operations", "TPC-H"],
        "drafted_answers": True,
        "expected": "answers within each ontology and says that it cannot join them",
    },
]

RESTRICTED_PROPERTIES = [
    {
        "concept": "Supplier contact",
        "property": "Email address",
        "column": "masterdata.vendor_contact.email_addr",
        "readable_by": ["Procurement leads"],
        "discovery_must_propose_protection": True,
    },
    {
        "concept": "Supplier contact",
        "property": "Phone number",
        "column": "masterdata.vendor_contact.phone_no",
        "readable_by": ["Procurement leads"],
        "discovery_must_propose_protection": True,
    },
    {
        "concept": "Supplier contract",
        "property": "Negotiated discount",
        "column": "contracts.supplier_contracts.negotiated_discount_pct",
        "readable_by": ["Controllers"],
        "confidential": True,
    },
]

PLANNED = [
    {
        "id": "workshop",
        "status": "built",
        "wave": "W2",
        "kind": "knowledge",
        "spec": "A scripted purchase-to-pay workshop with six speakers, as transcript; three documents, one in French "
        "whose statements come out in English with French excerpts; expected statements by type with parts and "
        "origins; three conflicts (one on the meaning of Open order) and four duplicates; planted side talk (start, "
        "end, a break, two off-topic exchanges) with the result of every sentence; three parts nobody says; the "
        "verdict of the data for each statement; Supplier named by both teams; a second transcript added later.",
        "data_now": "knowledge: the material in out/knowledge and tests/reference-data/knowledge, the expected "
        "results in truth.knowledge; the recording is the separate item workshop_audio",
    },
    {
        "id": "workshop_audio",
        "status": "planned",
        "wave": "W2",
        "kind": "knowledge",
        "spec": "The workshop as audio, for FR-CAP-05 and the check Heard clearly. Audio is recorded by people, never "
        "synthesised to look real. speech-script.json gives each utterance its speaker, text and a voice profile; "
        "whether it may drive speech synthesis is open.",
        "data_now": "no audio file is produced by the generator",
    },
    {
        "id": "second_definition",
        "status": "planned",
        "wave": "W2",
        "kind": "knowledge",
        "spec": "A document in which Finance defines Supplier in its own words (one home).",
    },
    {
        "id": "questions",
        "status": "planned",
        "wave": "W3",
        "kind": "questions",
        "spec": "Sixty questions with expected answers in three wordings: 30 on certified definitions, 20 generated "
        "(12 a selection can express, 8 needing a drafted query), 10 to refuse; ten of the fifty answerable "
        "need both ontologies; twenty are the target questions with the coverage expected at each planted "
        "release. Expected answers are computed from the truth file figures.",
    },
    {
        "id": "target_system",
        "status": "planned",
        "wave": "W5",
        "kind": "service",
        "spec": "A test service that accepts the changes of actions, counts calls with their idempotency keys, and "
        "can be made to fail or to answer twice (proof P5).",
    },
    {
        "id": "git_repository",
        "status": "planned",
        "wave": "W5",
        "kind": "service",
        "spec": "An empty Git repository of the test environment, read back after each sync.",
    },
    {
        "id": "bi_semantic_model",
        "status": "planned",
        "wave": "W4",
        "kind": "service",
        "spec": "A semantic model with three measures: one equal to On-time delivery rate, one computing late "
        "delivery by the confirmed date, one that no metric defines.",
    },
    {
        "id": "reference_agents",
        "status": "planned",
        "wave": "W6",
        "kind": "service",
        "spec": "A reference agent with an agent card and an A2A address whose card the test can change; a second "
        "one that connects over MCP only.",
    },
    {
        "id": "personal_agents",
        "status": "planned",
        "wave": "W6",
        "kind": "expectation",
        "spec": "Eight personal agents, two per template, with the messages each must send over 30 days of the "
        "generator's calendar; one whose person loses the app, one whose metric a release removes, one over "
        "the limit.",
    },
]
