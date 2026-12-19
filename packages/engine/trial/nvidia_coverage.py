"""Criterion 1, second reading: what the NVIDIA engine's own model covers, before any grounding.

    uv run python -m trial.nvidia_coverage

For each planted binding of the truth file: does the engine's model hold a term over the true table,
an attribute over the true column, and a semantic foreign key over the true join? This reads the
export only and calls no model. The same snapshot supplies the coverage measurements, the local
archive and its fingerprint. Writes docs/trials/T-001/discovery-nvidia-coverage.json.
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

import yaml

from ontaix_engine.models.catalog import TableRef
from ontaix_engine.nvidia.export_model import ExportedModel, parse_export
from trial import common, truth


def main() -> None:
    truth_doc = truth.load()
    fingerprint = truth_doc.get("generator", {}).get("data_sha256")
    if not isinstance(fingerprint, str) or not re.fullmatch(r"[a-f0-9]{64}", fingerprint):
        raise ValueError("Missing or invalid reference data fingerprint.")
    snapshot = common.nvidia_engine().snapshot()
    try:
        model = parse_export(snapshot.content)
        if any(not isinstance(term.name, str) or not term.name.strip() for term in model.terms):
            raise ValueError("Invalid term name")
    except (yaml.YAMLError, KeyError, TypeError, AttributeError, ValueError) as error:
        # A parser error can quote model content. Keep it out of the command output.
        raise ValueError(f"The NVIDIA export is unreadable ({type(error).__name__}).") from None
    if not model.tables:
        raise ValueError("The NVIDIA export contains no catalog tables.")
    report = coverage(model, truth_doc)
    report["truth_data_sha256"] = fingerprint
    report["export_sha256"] = snapshot.sha256
    report["terms_total"] = len(model.terms)
    report["foreign_keys_total"] = len(model.foreign_keys)
    payload = {**common.run_info("nvidia-coverage"), **report}
    # Preserve the snapshot's UTF-8 bytes even on hosts that translate newlines.
    common.LOGS.mkdir(parents=True, exist_ok=True)
    (common.LOGS / "nvidia-export.yaml").write_bytes(snapshot.content.encode("utf-8"))
    path = common.write_result("discovery-nvidia-coverage", payload)
    for key in ("concepts", "properties", "relationships"):
        print(key, report[key])
    print(path)


def coverage(model: ExportedModel, truth_doc: dict[str, Any]) -> dict[str, Any]:
    names: dict[TableRef, list[str]] = defaultdict(list)
    for term in model.terms:
        if len(term.tables) == 1:
            names[term.tables[0]].append(term.name)
    attributes = model.attributes
    mapped = {(term.tables[0], model.columns[attr.column_id].name) for term, attr in attributes.values()}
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
        terms = sorted(names.get(ref, []))
        concepts.append(
            {
                "concept": c["concept"],
                "table": ref.qualified,
                "term": terms[0] if len(terms) == 1 else None,
                **({"terms": terms} if len(terms) > 1 else {}),
            }
        )
        for p in c["properties"]:
            properties.append(
                {
                    "concept": c["concept"],
                    "property": p["property"],
                    "column": f"{ref.qualified}.{p['column']}",
                    "attribute": (ref, p["column"]) in mapped,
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
        found = sum(1 for r in rows if r[key] or (key == "term" and r.get("terms")))
        return {"found": found, "planted": len(rows), "share": round(found / len(rows), 4) if rows else None}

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
