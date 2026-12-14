"""FR-18 completion rules: pure functions, no database.

An unsent response (a draft) is in progress while the respondent may still come back to it,
and stopped once it has not been saved for STOPPED_AFTER or the survey has closed.
"""

import statistics
from datetime import timedelta

from core.enums import SurveyStatus

STOPPED_AFTER = timedelta(hours=24)

IN_PROGRESS = "in_progress"
STOPPED = "stopped"


def draft_state(updated_at, survey_status, now):
    """Return "stopped" or "in_progress"; a paused survey follows the clock like a published one."""
    if survey_status == SurveyStatus.CLOSED or now - updated_at > STOPPED_AFTER:
        return STOPPED
    return IN_PROGRESS


def _question_id(entry):
    """Return the entry's integer question_id, or None for a malformed entry."""
    if not isinstance(entry, dict):
        return None
    question_id = entry.get("question_id")
    return question_id if type(question_id) is int else None


def reached_question_ids(timings, answers):
    """Return the ids of the questions a draft reached: timed above 0 ms, or answered."""
    reached = set()
    for entry in timings or []:
        question_id = _question_id(entry)
        active_ms = entry.get("active_ms") if question_id is not None else None
        if isinstance(active_ms, (int, float)) and active_ms > 0:
            reached.add(question_id)
    for entry in answers or []:
        question_id = _question_id(entry)
        if question_id is None:
            continue
        text = entry.get("answer_value")
        option_ids = entry.get("selected_option_ids")
        if (
            entry.get("selected_option_id") is not None
            or entry.get("rating_value") is not None
            or (isinstance(text, str) and text.strip())
            or (isinstance(option_ids, list) and option_ids)
        ):
            reached.add(question_id)
    return reached


def last_reached(question_ids_in_order, reached):
    """Return the last id of the order that was reached, or None when none was."""
    for question_id in reversed(question_ids_in_order):
        if question_id in reached:
            return question_id
    return None


def median_ms(values):
    """Return the median rounded down to a whole millisecond, or None for no values."""
    if not values:
        return None
    return int(statistics.median(values))


def percent(part, whole):
    """Return part of whole as a whole percent rounded half up, or None when whole is 0."""
    if whole == 0:
        return None
    return (200 * part + whole) // (2 * whole)
