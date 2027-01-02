"""Direct integer reference calculations for print-run questions A01 to A16."""

from collections import defaultdict
from datetime import date
from typing import NamedTuple

Line = tuple[int, int, date, str, int, int]


class _Print(NamedTuple):
    line_id: int
    run_id: int
    day: date
    outcome: str
    sheets: int
    cents: int


def _per_ten_thousand(count: int, total: int) -> int:
    if total == 0:
        return 0
    whole, remainder = divmod(count * 10_000, total)
    return whole + int(2 * remainder >= total)


def direct(rows: list[Line]) -> dict[str, int]:
    answers = {f"A{i:02d}": 0 for i in range(1, 17)}
    runs: dict[int, list[_Print]] = defaultdict(list)
    for row in rows:
        line = _Print(*row)
        runs[line.run_id].append(line)
        if line.outcome == "E" and line.sheets >= 10 and line.cents < 5000:
            answers["A13"] += 1
        if line.outcome in ("P", "V") and 5 <= line.sheets <= 50:
            answers["A14"] += line.cents

    passed_lines = error_lines = passed_runs = passed_void_runs = 0
    for run in runs.values():
        run.sort(key=lambda line: (line.day, line.line_id))
        first_day = [line for line in run if line.day == run[0].day]
        last_day = [line for line in run if line.day == run[-1].day]
        passed = [line for line in run if line.outcome == "P"]
        errors = [line for line in run if line.outcome == "E"]
        void_days = {line.day for line in run if line.outcome == "V"}

        # On each boundary day the lines are still ordered by increasing ID.
        if first_day[-1].outcome == "E":
            answers["A01"] += first_day[-1].sheets
        if last_day[0].outcome == "P":
            answers["A02"] += 1
        if passed:
            answers["A03"] += passed[0].cents
        if errors:
            answers["A04"] += errors[-1].sheets

        answers["A05"] += sum(line.cents for line in run[-2:] if line.outcome == "P")
        if len(run) >= 2:
            answers["A06"] += run[0].sheets + run[1].sheets
        answers["A07"] += sum(line.cents for line in first_day)
        answers["A08"] += sum(line.sheets for line in last_day if line.outcome == "E")

        if len(passed) >= 2:
            answers["A09"] += sum(line.cents for line in run)
        if len(errors) == 1:
            answers["A10"] += sum(line.sheets for line in run)
        if len(void_days) >= 2:
            answers["A11"] += len(run)
        if void_days & {line.day for line in passed} & {line.day for line in errors}:
            answers["A12"] += sum(line.cents for line in run)

        passed_lines += len(passed)
        error_lines += len(errors)
        if passed:
            passed_runs += 1
            if void_days:
                passed_void_runs += 1

    answers["A15"] = _per_ten_thousand(error_lines, passed_lines + error_lines)
    answers["A16"] = _per_ten_thousand(passed_void_runs, passed_runs)
    return answers
