"""FR-18 (TASK-68): CompletionService, the completion and drop-off figures of a survey.

These tests run at the real threshold, services.disclosure.MIN_GROUP_SIZE (5 responses).
"""

from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.core.models import (
    Question,
    QuestionOption,
    Response,
    ResponseDraft,
    ResponseQuality,
    Survey,
    User,
)
from core.enums import AccountStatus, QuestionType, SurveyStatus, UserType
from core.exceptions import UnauthorizedAction
from services.completion_service import CompletionService
from services.presentation_order import respondent_order

pytestmark = pytest.mark.django_db

NOW = timezone.now()
ROW_KEYS = {"position", "question_text", "is_attention_check", "count", "share"}


def make_user(email, user_type):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name="Test User",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


def make_respondent():
    return make_user(f"respondent-completion-{User.objects.count()}@example.com", UserType.RESPONDENT)


@pytest.fixture
def provider():
    return make_user("provider-completion@example.com", UserType.SERVICE_PROVIDER)


@pytest.fixture
def survey(provider):
    """Published survey: a choice, a rating and a rating attention check, stored in that order."""
    survey = Survey.objects.create(
        provider=provider, title="Completion", status=SurveyStatus.PUBLISHED
    )
    choice = Question.objects.create(
        survey=survey,
        question_text="Pick one",
        question_type=QuestionType.MULTIPLE_CHOICE,
        order_index=0,
    )
    QuestionOption.objects.create(question=choice, option_text="A", order_index=0)
    Question.objects.create(
        survey=survey,
        question_text="Rate it",
        question_type=QuestionType.RATING_SCALE,
        order_index=1,
    )
    Question.objects.create(
        survey=survey,
        question_text="Choose 3",
        question_type=QuestionType.RATING_SCALE,
        order_index=2,
        is_attention_check=True,
        expected_rating=3,
    )
    return survey


def questions(survey):
    return list(survey.questions.order_by("order_index", "question_id"))


def add_response(survey, elapsed_s=60, excluded=False, active_ms=None, signals_ok=True):
    """Store one submitted response; elapsed_s None stores no started_at (an older response)."""
    response = Response.objects.create(
        survey=survey, respondent=make_respondent(), is_excluded=excluded
    )
    submitted_at = NOW - timedelta(hours=1)
    started_at = None if elapsed_s is None else submitted_at - timedelta(seconds=elapsed_s)
    Response.objects.filter(pk=response.pk).update(
        submitted_at=submitted_at, started_at=started_at
    )
    if active_ms is not None:
        ResponseQuality.objects.create(
            response=response, survey=survey, active_ms=active_ms, signals_ok=signals_ok
        )
    return response


def add_draft(survey, hours_ago=0, answers=(), timings=(), respondent=None):
    """Store one draft last saved hours_ago before NOW."""
    draft = ResponseDraft.objects.create(
        survey=survey,
        respondent=respondent or make_respondent(),
        answers=list(answers),
        timings=list(timings),
    )
    ResponseDraft.objects.filter(pk=draft.pk).update(updated_at=NOW - timedelta(hours=hours_ago))
    return draft


def completion(provider, survey):
    return CompletionService().get_completion(provider, survey.survey_id, now=NOW)


def counts(result):
    return [row["count"] for row in result["stopped_rows"]]


class FailingRepository:
    """Fails the test when the locked path reads a draft or a question."""

    def __getattr__(self, name):
        raise AssertionError(f"locked results must not read {name}")


def test_locked_below_five_responses_reads_no_draft_or_question(provider, survey):
    for _ in range(4):
        add_response(survey)
    add_draft(survey)
    service = CompletionService(
        draft_repository=FailingRepository(), question_repository=FailingRepository()
    )

    assert service.get_completion(provider, survey.survey_id, now=NOW) == {
        "locked": True,
        "response_count": 4,
    }


@pytest.fixture
def mixed(survey):
    """5 responses (one excluded, one without started_at), 2 recent and 2 old drafts."""
    q1, q2, _ = questions(survey)
    add_response(survey, elapsed_s=60, active_ms=10_000)
    add_response(survey, elapsed_s=120, active_ms=20_000)
    add_response(survey, elapsed_s=180, active_ms=40_000, excluded=True)
    add_response(survey, elapsed_s=600, active_ms=1_000, signals_ok=False)
    add_response(survey, elapsed_s=None)
    add_draft(survey, hours_ago=0)
    add_draft(survey, hours_ago=0, answers=[{"question_id": q1.question_id, "selected_option_id": 1}])
    add_draft(
        survey,
        hours_ago=26,
        timings=[{"question_id": q1.question_id, "active_ms": 500}],
        answers=[{"question_id": q2.question_id, "rating_value": 4}],
    )
    add_draft(survey, hours_ago=26)
    return survey


def test_the_counts_rate_and_notes(provider, mixed):
    result = completion(provider, mixed)

    assert set(result) == {
        "locked",
        "started",
        "submitted",
        "in_progress",
        "stopped",
        "rate",
        "active_median_ms",
        "active_count",
        "elapsed_median_ms",
        "elapsed_count",
        "older_count",
        "excluded_count",
        "shuffled",
        "stopped_rows",
    }
    assert result["locked"] is False
    assert result["started"] == 9
    assert result["submitted"] == 5
    assert result["in_progress"] == 2
    assert result["stopped"] == 2
    assert result["rate"] == 56
    assert result["older_count"] == 1
    assert result["excluded_count"] == 1
    assert result["shuffled"] is False


def test_both_medians_and_their_counts(provider, mixed):
    result = completion(provider, mixed)

    # Valid evidence only: 10 s, 20 s and 40 s; the response with signals_ok False is left out.
    assert result["active_median_ms"] == 20_000
    assert result["active_count"] == 3
    # The four responses with a started_at: 60, 120, 180 and 600 s.
    assert result["elapsed_median_ms"] == 150_000
    assert result["elapsed_count"] == 4


def test_every_question_has_a_row_with_its_share(provider, mixed):
    q1, q2, q3 = questions(mixed)
    rows = completion(provider, mixed)["stopped_rows"]

    assert all(set(row) == ROW_KEYS for row in rows)
    assert rows == [
        {"position": None, "question_text": None, "is_attention_check": False, "count": 1, "share": 50},
        {"position": 1, "question_text": "Pick one", "is_attention_check": False, "count": 0, "share": 0},
        {"position": 2, "question_text": "Rate it", "is_attention_check": False, "count": 1, "share": 50},
        {"position": 3, "question_text": "Choose 3", "is_attention_check": True, "count": 0, "share": 0},
    ]


def test_a_stopped_draft_that_reached_nothing_is_in_the_first_row(provider, survey):
    for _ in range(5):
        add_response(survey)
    add_draft(survey, hours_ago=30)

    result = completion(provider, survey)

    assert counts(result) == [1, 0, 0, 0]
    assert result["stopped_rows"][0]["share"] == 100


def test_no_stopped_draft_gives_no_share(provider, survey):
    for _ in range(5):
        add_response(survey)
    add_draft(survey, hours_ago=1)

    result = completion(provider, survey)

    assert result["stopped"] == 0
    assert result["in_progress"] == 1
    assert counts(result) == [0, 0, 0, 0]
    assert all(row["share"] is None for row in result["stopped_rows"])


def test_a_closed_surveys_recent_draft_is_stopped(provider, survey):
    for _ in range(5):
        add_response(survey)
    add_draft(survey, hours_ago=0)
    Survey.objects.filter(pk=survey.pk).update(status=SurveyStatus.CLOSED)

    result = completion(provider, survey)

    assert result["in_progress"] == 0
    assert result["stopped"] == 1


def test_a_shuffled_survey_follows_each_respondents_order(provider, survey):
    Survey.objects.filter(pk=survey.pk).update(shuffle_questions=True)
    for _ in range(5):
        add_response(survey)
    q1, q2, q3 = questions(survey)
    expected = {q.question_id: 0 for q in (q1, q2, q3)}
    orders_seen = set()
    # Every draft reached the first two stored questions; which one was last depends on the
    # respondent's own order. Add drafts until both orders of the two have been seen.
    for _ in range(40):
        respondent = make_respondent()
        order = [
            q.question_id
            for q in respondent_order(
                [q1, q2, q3], lambda q: q.question_id, survey.survey_id, respondent.user_id, "questions"
            )
        ]
        last = max((q1.question_id, q2.question_id), key=order.index)
        expected[last] += 1
        orders_seen.add(last)
        add_draft(
            survey,
            hours_ago=48,
            respondent=respondent,
            answers=[
                {"question_id": q1.question_id, "selected_option_id": 1},
                {"question_id": q2.question_id, "rating_value": 2},
            ],
        )
        if len(orders_seen) == 2:
            break
    assert len(orders_seen) == 2

    result = completion(provider, survey)

    assert result["shuffled"] is True
    assert counts(result) == [0, expected[q1.question_id], expected[q2.question_id], 0]


def test_another_provider_and_a_respondent_are_refused(survey):
    for _ in range(5):
        add_response(survey)
    other = make_user("other-provider-completion@example.com", UserType.SERVICE_PROVIDER)

    for user in (other, make_respondent()):
        with pytest.raises(UnauthorizedAction):
            CompletionService().get_completion(user, survey.survey_id, now=NOW)


def query_count(provider, survey, drafts):
    for index in range(drafts):
        add_draft(survey, hours_ago=30 if index % 2 else 0)
    with CaptureQueriesContext(connection) as captured:
        completion(provider, survey)
    return len(captured.captured_queries)


def test_the_query_count_does_not_grow_with_the_drafts(provider, survey):
    for _ in range(5):
        add_response(survey, active_ms=5_000)
    one = query_count(provider, survey, 1)
    ten = query_count(provider, survey, 9)

    assert one == ten
    # The owner check, the count, questions, responses, drafts and valid active times.
    assert one == 6
