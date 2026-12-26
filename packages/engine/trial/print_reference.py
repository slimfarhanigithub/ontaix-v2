"""Cross-check the two independent transcriptions before grading any drafts."""

from __future__ import annotations

import json

from trial.postgres_load import _check, _sha, _strict
from trial.press_data import SEEDS, rows
from trial.press_math import direct
from trial.press_sqlite import sqlite_answers
from trial.print_holdout import AUTHOR, QUESTIONS, RULES, verified


def terms() -> dict[str, str]:
    questions = json.loads(verified("questions.json", QUESTIONS))
    rules = json.loads(verified("rules.json", RULES))
    packet = [[k, q, rule] for (k, q), (key, rule) in zip(questions, rules, strict=True) if k == key]
    _check(len(packet) == 20 and _sha(_strict(packet)) == AUTHOR)
    return {k: term for k, term in rules if k.startswith("U")}


def reference() -> dict[str, list[int]]:
    answers: dict[str, list[int]] = {f"A{i:02d}": [] for i in range(1, 17)}
    for seed in SEEDS:
        data = rows(seed)
        values = direct(data)
        _check(values.keys() == answers.keys() and values == sqlite_answers(data))
        for key in answers:
            answers[key].append(values[key])
    return answers
