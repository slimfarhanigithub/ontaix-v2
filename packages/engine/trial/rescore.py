"""Score stored results again against the current truth file, without running an engine again.

    uv run python -m trial.rescore discovery-native drafting-native ...

A discovery result is stored whole; a drafting result stores the figure the trial read from each
draft. Only the expected side changes. The file keeps its run and gains ``rescored`` with the
digest of the truth file used.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from decimal import Decimal

from ontaix_engine.models.candidates import DiscoveryResult
from trial import common, questions, truth
from trial.score_discovery import score, score_defects


def main() -> None:
    truth_doc = truth.load()
    digest = truth_doc["generator"]["data_sha256"]
    for name in sys.argv[1:]:
        path = common.RESULTS / f"{name}.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        if name.startswith("discovery-"):
            result = DiscoveryResult.model_validate(payload["result"])
            payload["scores"] = score(result, truth_doc)
            payload["defects"] = score_defects(result, truth_doc)
        else:
            by_id = {q.id: q for q in questions.build(truth_doc)}
            for row in payload["rows"]:
                question = by_id[row["id"]]
                row["expected"] = str(question.expected) if question.expected is not None else "refusal"
                if row.get("sql"):
                    figure = Decimal(row["figure"]) if row.get("figure") is not None else None
                    row["correct"] = question.kind != "refuse" and questions.is_correct(question, figure)
                else:
                    row["correct"] = question.kind == "refuse"
            payload["correct"] = sum(r["correct"] for r in payload["rows"])
        payload["truth_data_sha256"] = digest
        payload["rescored"] = datetime.now(UTC).isoformat(timespec="seconds")
        path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
        print(name, payload.get("correct", payload.get("scores", {}).get("concepts")))


if __name__ == "__main__":
    main()
