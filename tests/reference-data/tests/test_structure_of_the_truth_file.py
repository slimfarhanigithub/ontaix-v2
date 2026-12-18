"""US-140: the truth file states the workspaces, items, connections, apps and audiences that a
test creates through the product, and they name one another consistently."""

from __future__ import annotations

SOURCES_OF_THE_GENERATOR = {"erp", "fin", "wms", "contracts", "tpch"}


def _items_by_path(truth: dict) -> dict[str, list[dict]]:
    paths: dict[str, list[dict]] = {}
    for item in truth["items"]:
        paths.setdefault(f"{item['workspace']}/{item['name']}", []).append(item)
    return paths


# proves: US-140/C2
def test_us140_every_item_lives_in_a_stated_workspace_and_folder(truth):
    folders = {w["name"]: {"", *(f["path"] for f in w["folders"])} for w in truth["workspaces"]}
    assert len(folders) == len(truth["workspaces"]), "two workspaces share a name"
    misplaced = [
        (i["type"], i["name"], i["workspace"], i["folder"])
        for i in truth["items"]
        if i["workspace"] not in folders or i["folder"] not in folders[i["workspace"]]
    ]
    assert misplaced == []
    for workspace in folders:
        assert any(i["workspace"] == workspace for i in truth["items"]), f"{workspace} holds no item"
    stated_types = {i["type"] for i in truth["items"]}
    assert {"data_source", "dataset", "knowledge", "ontology", "process", "app"} <= stated_types


# proves: US-140/C2
def test_us140_every_data_source_item_reads_a_generated_source_and_every_dataset_its_data_source(truth):
    generated = {d["name"] for d in truth["data_sources"]}
    assert generated >= SOURCES_OF_THE_GENERATOR
    data_sources = {(i["workspace"], i["name"]): i for i in truth["items"] if i["type"] == "data_source"}
    unknown = [i["name"] for i in data_sources.values() if i.get("source") not in SOURCES_OF_THE_GENERATOR]
    assert unknown == []
    assert {i["source"] for i in data_sources.values()} == SOURCES_OF_THE_GENERATOR
    orphans = [
        i["name"]
        for i in truth["items"]
        if i["type"] == "dataset" and (i["workspace"], i["data_source"]) not in data_sources
    ]
    assert orphans == []


# proves: US-140/C2
def test_us140_every_connection_joins_two_stated_items_and_a_withheld_one_says_what_it_must_not_give(truth):
    paths = _items_by_path(truth)
    dangling = [(c["from"], c["to"]) for c in truth["connections"] if c["from"] not in paths or c["to"] not in paths]
    assert dangling == []
    statuses = {c["status"] for c in truth["connections"]}
    assert statuses == {"approved", "requested", "refused", "removed"}
    for c in truth["connections"]:
        if c["status"] != "approved":
            assert c["must_not_give"].strip(), c
    pairs = [(c["from"], c["to"], c.get("kind")) for c in truth["connections"]]
    assert len(pairs) == len(set(pairs)), "a connection is stated twice"


# proves: US-140/C2
def test_us140_every_app_is_an_item_on_stated_ontologies_with_an_audience_of_stated_groups(truth):
    groups = {g["name"] for g in truth["groups"]}
    assert len(groups) == len(truth["groups"]), "two groups share a name"
    app_items = {(i["workspace"], i["name"]) for i in truth["items"] if i["type"] == "app"}
    ontologies = {i["name"] for i in truth["items"] if i["type"] == "ontology"}
    assert {(a["workspace"], a["name"]) for a in truth["apps"]} == app_items
    for app in truth["apps"]:
        assert app["audience"], f"{app['name']} has no audience"
        assert set(app["audience"]) <= groups, app["name"]
        assert app["ontologies"] and set(app["ontologies"]) <= ontologies, app["name"]
    audiences = {g for a in truth["apps"] for g in a["audience"]}
    assert audiences, "no app names an audience"
