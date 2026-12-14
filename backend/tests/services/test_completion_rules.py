"""FR-18 (TASK-68): the pure completion rules; no database."""

from datetime import datetime, timedelta, timezone

from core.enums import SurveyStatus
from services.completion_rules import (
    STOPPED_AFTER,
    draft_state,
    last_reached,
    median_ms,
    percent,
    reached_question_ids,
)

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)


def state(age, status=SurveyStatus.PUBLISHED):
    return draft_state(NOW - age, status, NOW)


def test_stopped_after_is_24_hours():
    assert STOPPED_AFTER == timedelta(hours=24)


def test_a_draft_saved_under_24_hours_ago_is_in_progress():
    assert state(timedelta(hours=24) - timedelta(seconds=1)) == "in_progress"


def test_a_draft_saved_exactly_24_hours_ago_is_in_progress():
    assert state(timedelta(hours=24)) == "in_progress"


def test_a_draft_saved_over_24_hours_ago_is_stopped():
    assert state(timedelta(hours=24, seconds=1)) == "stopped"


def test_a_closed_survey_stops_every_draft():
    assert state(timedelta(minutes=1), SurveyStatus.CLOSED) == "stopped"


def test_a_paused_survey_follows_the_clock():
    assert state(timedelta(minutes=1), SurveyStatus.PAUSED) == "in_progress"
    assert state(timedelta(hours=25), SurveyStatus.PAUSED) == "stopped"


def test_a_timing_of_zero_reaches_nothing():
    assert reached_question_ids([{"question_id": 1, "active_ms": 0}], []) == set()


def test_a_blank_text_answer_reaches_nothing():
    assert reached_question_ids([], [{"question_id": 1, "answer_value": "  "}]) == set()


def test_a_rating_answer_without_a_timing_is_reached():
    assert reached_question_ids([], [{"question_id": 2, "rating_value": 4}]) == {2}


def test_timings_and_answers_both_count():
    timings = [{"question_id": 1, "active_ms": 1200}]
    answers = [
        {"question_id": 2, "selected_option_id": 9},
        {"question_id": 3, "answer_value": "Fine"},
    ]
    assert reached_question_ids(timings, answers) == {1, 2, 3}


def test_malformed_entries_are_ignored():
    timings = [{"question_id": "1", "active_ms": 500}, {"active_ms": 500}, "x"]
    answers = [{"question_id": None, "rating_value": 3}, {"rating_value": 3}, 7]
    assert reached_question_ids(timings, answers) == set()


def test_last_reached_follows_the_given_order():
    assert last_reached([3, 1, 2], {1, 3}) == 1


def test_last_reached_ignores_ids_outside_the_order():
    assert last_reached([1, 2], {1, 99}) == 1


def test_last_reached_is_none_when_nothing_was_reached():
    assert last_reached([1, 2], set()) is None


def test_median_ms():
    assert median_ms([]) is None
    assert median_ms([5]) == 5
    assert median_ms([4, 7]) == 5
    assert median_ms([1, 2, 3, 4, 100]) == 3


def test_percent_rounds_half_up():
    assert percent(0, 0) is None
    assert percent(1, 3) == 33
    assert percent(1, 2) == 50
    assert percent(2, 3) == 67
    assert percent(48, 62) == 77
