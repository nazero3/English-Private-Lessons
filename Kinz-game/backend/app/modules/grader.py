"""Server-side scoring. Never trust client-reported correctness."""

from __future__ import annotations

import re
from dataclasses import dataclass


def normalize_answer(value: str) -> str:
    text = (value or "").strip().lower()
    text = text.replace("’", "'").replace("`", "'")
    text = re.sub(r"\s+", " ", text)
    return text


@dataclass(frozen=True)
class GradeResult:
    correct: bool
    expected_display: str


def grade_item(item: dict, student_answer: str) -> GradeResult:
    """
    Grade one snapshot item.

    Supported types:
    - fill: expected string (or list of acceptable answers)
    - mcq: expected is correct option text OR options[] + correct index
    - match: expected is canonical pair string "left=right" (student sends same)
    """
    item_type = (item.get("type") or "fill").lower()
    raw_expected = item.get("answer", item.get("expected", ""))

    if item_type == "mcq":
        options = item.get("options") or []
        if "correct" in item and isinstance(item["correct"], int) and options:
            idx = item["correct"]
            expected_text = str(options[idx]) if 0 <= idx < len(options) else ""
        else:
            expected_text = str(raw_expected)
        ok = normalize_answer(student_answer) == normalize_answer(expected_text)
        # Also allow answering by index
        if not ok and student_answer.strip().isdigit() and options:
            try:
                i = int(student_answer.strip())
                ok = 0 <= i < len(options) and normalize_answer(options[i]) == normalize_answer(
                    expected_text
                )
            except ValueError:
                pass
        return GradeResult(correct=ok, expected_display=expected_text)

    if item_type == "match":
        expected_text = str(raw_expected)
        ok = normalize_answer(student_answer) == normalize_answer(expected_text)
        return GradeResult(correct=ok, expected_display=expected_text)

    # fill / default — accept list of alternatives
    if isinstance(raw_expected, list):
        accepted = [normalize_answer(str(a)) for a in raw_expected]
        expected_display = str(raw_expected[0]) if raw_expected else ""
    else:
        accepted = [normalize_answer(str(raw_expected))]
        expected_display = str(raw_expected)
    ok = normalize_answer(student_answer) in accepted
    return GradeResult(correct=ok, expected_display=expected_display)
