"""Criterion 1 of trial T-001: discovery on the reference data, scored by the truth file.

    uv run python -m trial.run_discovery native
    uv run python -m trial.run_discovery nvidia [--no-compile]

The first report goes to docs/trials/T-001/. Repeats go to separate folders in .engine/runs/.
The NVIDIA run requests compilation first unless ``--no-compile`` selects its latest model.
"""

from __future__ import annotations

import argparse
import time
from datetime import datetime

from ontaix_engine.discovery_scope import require_scope
from trial import common, truth
from trial.score_discovery import score, score_defects
from trial.trino_source import TrinoMetadataSource


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("engine", choices=["native", "nvidia"])
    parser.add_argument("--no-compile", action="store_true")
    args = parser.parse_args()

    label = f"discovery-{args.engine}"
    common.set_run_label(label)
    truth_doc = truth.load()
    source = TrinoMetadataSource()
    scope = common.scope(source, truth_doc)
    require_scope(scope)
    started = time.monotonic()
    if args.engine == "native":
        as_of = datetime.fromisoformat(truth_doc["generator"]["as_of"])
        result = common.native_engine(source).discover(scope, now=as_of)
    else:
        engine = common.nvidia_engine()
        if not args.no_compile:
            engine.compile_and_wait()
        result = engine.candidates(scope, engine.export())
    seconds = round(time.monotonic() - started, 1)

    scores = score(result, truth_doc)
    defects = score_defects(result, truth_doc)
    path = common.write_provider_run(
        f"discovery-{args.engine}",
        {
            **common.run_info(label),
            "truth_data_sha256": truth_doc["generator"]["data_sha256"],
            "engine": result.engine,
            "seconds": seconds,
            "scope_tables": len(scope.tables),
            "scores": scores,
            "defects": defects,
            "joins_proposed": len(result.joins),
            "new_concepts_proposed": len(result.new_concepts),
            "result": result.model_dump(mode="json"),
        },
    )
    print(f"concepts {scores['concepts']}")
    print(f"properties {scores['properties']}")
    print(f"relationships {scores['relationships']}")
    print(f"precision {scores['precision']}")
    print(f"defects with exact count: {sum(d['reported_with_exact_count'] for d in defects)} of 6")
    print(f"written {path}")


if __name__ == "__main__":
    main()
