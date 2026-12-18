"""Criterion 1, second reading: what the NVIDIA engine's own model covers, before any grounding.

    uv run python -m trial.nvidia_coverage

For each planted binding of the truth file: does the engine's model hold a term over the true table,
an attribute over the true column, and a semantic foreign key over the true join? This reads the
export only and calls no model. It is the upper bound of what grounding by name can find. It also
keeps the engine's term name for each planted concept, and the profile flags (``is_unique``) the
engine stored for the columns of the planted defects. Writes docs/trials/T-001/discovery-nvidia-coverage.json.
"""

from __future__ import annotations

from typing import Any

from ontaix_engine.nvidia.export_model import ExportedModel
from trial import common, truth


def main() -> None:
    truth_doc = truth.load()
    engine = common.nvidia_engine()
    snapshot = engine.snapshot()
    (common.REPO / ".engine" / "logs" / "nvidia-export.yaml").write_text(snapshot.content, encoding="utf-8")
    model = engine.export()
    report = coverage(model, truth_doc)
    report["export_sha256"] = snapshot.sha256
    report["terms_total"] = len(model.terms)
    report["foreign_keys_total"] = len(model.foreign_keys)
    path = common.write_result("discovery-nvidia-coverage", {**common.run_info("nvidia-coverage"), **report})
    for key in ("concepts", "properties", "relationships"):
        print(key, report[key])
    print(path)


def coverage(model: ExportedModel, truth_doc: dict[str, Any]) -> dict[str, Any]:
    term_of_table = {t.tables[0]: t for t in model.terms if t.tables}
    column_ids = {(c.table, c.name): c.id for c in model.columns.values()}
    attributes = model.attributes
    fk_pairs = set()
    for fk in model.foreign_keys:
        source = model.columns.get(fk.column_id)
        target = attributes.get(fk.attribute_id)
        target_column = model.columns.get(target[1].column_id) if target else None
        if source and target_column:
            fk_pairs.add(frozenset({(source.table, source.name), (target_column.table, target_column.name)}))

    concepts, properties, relationships = [], [], []
    for c in truth.concepts(truth_doc):
        ref = truth.table_ref(c["source"], c["table"])
        term = term_of_table.get(ref)
        concepts.append(
            {"concept": c["concept"], "table": ref.qualified, "term": term.name if term else None}
        )
        mapped = {a.column_id for a in term.attributes} if term else set()
        for p in c["properties"]:
            properties.append(
                {
                    "concept": c["concept"],
                    "property": p["property"],
                    "column": f"{ref.qualified}.{p['column']}",
                    "attribute": column_ids.get((ref, p["column"])) in mapped,
                }
            )
    for rel in truth_doc["reference_model"]["relationships"]:
        left, right = truth.column_ref(rel["column"]), truth.column_ref(rel["refers_to"])
        relationships.append(
            {
                "relationship": rel["relationship"],
                "cross_source": left[0].source != right[0].source,
                "found": frozenset({left, right}) in fk_pairs,
            }
        )

    def share(rows: list[dict[str, Any]], key: str) -> dict[str, Any]:
        found = sum(1 for r in rows if r[key])
        return {"found": found, "planted": len(rows), "share": round(found / len(rows), 4)}

    same_source = [r for r in relationships if not r["cross_source"]]
    return {
        "concepts": share(concepts, "term"),
        "properties": share(properties, "attribute"),
        "relationships": share(relationships, "found"),
        "relationships_within_one_source": share(same_source, "found"),
        "rows": {"concepts": concepts, "properties": properties, "relationships": relationships},
    }


if __name__ == "__main__":
    main()
