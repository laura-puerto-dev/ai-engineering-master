import pytest

from pista.exams import EXAM_CALENDAR


def test_exam_calendar_is_immutable() -> None:
    with pytest.raises(TypeError):
        EXAM_CALENDAR["X"] = None  # type: ignore[index]


def test_gh_t3_demo_exam_entry_is_present() -> None:
    entry = EXAM_CALENDAR["GH-T3"]

    assert entry.topics
    assert entry.question_types
