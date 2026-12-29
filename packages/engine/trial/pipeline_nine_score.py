"""The five criteria of the fifth comparison: those of the fourth, on the businesses of the fifth.

The criteria, the count of questions with a wrong figure and the table are the functions of
`pipeline_eight_score`, executed unchanged by `pipeline_nine_bound` on the grading of this study.
"""

from __future__ import annotations

from trial import pipeline_nine_bound

_CRITERIA = pipeline_nine_bound.module("pipeline_eight_score")

CRITERIA: tuple[str, ...] = _CRITERIA.CRITERIA
ahead = _CRITERIA.ahead
wrong_questions = _CRITERIA.wrong_questions
evaluate = _CRITERIA.evaluate
table = _CRITERIA.table
