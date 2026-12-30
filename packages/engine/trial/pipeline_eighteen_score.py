"""The five criteria of the fourteenth comparison: the owner's criteria of the sixth, unchanged.

The criteria, the count of questions with a wrong figure, the reported comparisons and the table
are the functions of `pipeline_ten_score`, executed unchanged by `pipeline_eighteen_bound` on the
grading of this study.
"""

from __future__ import annotations

from trial import pipeline_eighteen_bound

_CRITERIA = pipeline_eighteen_bound.module("pipeline_ten_score")

CRITERIA: tuple[str, ...] = _CRITERIA.CRITERIA
FLOOR: int = _CRITERIA.FLOOR
not_behind = _CRITERIA.not_behind
wrong_questions = _CRITERIA.wrong_questions
ahead = _CRITERIA.ahead
evaluate = _CRITERIA.evaluate
table = _CRITERIA.table
