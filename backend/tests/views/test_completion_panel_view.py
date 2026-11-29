"""TASK-68 (board W-18, FR-18): the "Completion" card of the analytics page.

These tests run at the real threshold, services.disclosure.MIN_GROUP_SIZE (5 responses).
"""

import re
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.analysis.views import _duration_label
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
from services.completion_service import CompletionService

pytestmark = pytest.mark.django_db

MARKER = "<!-- W-18: completion and drop-off (FR-18) -->"
TITLE = '<h2 class="section-title">Completion</h2>'
DEFINITION = (
    "Started counts everyone who opened the survey in the app. An unsent response counts as "
    "stopped when it has not been saved for 24 hours, or when the survey has closed."
)
FILTER_NOTE = "Completion covers all respondents; the filter does not apply to it."
EXCLUDED_NOTE = "Excluded responses still count as submitted."
EMPTY = "No respondent has stopped yet."
LONG_TEXT = "How would you describe the time it took to find the answer you needed on our website today?"


def make_user(email, user_type):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name="Test User",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


def make_respondent():
    return make_user(f"respondent-w18-{User.objects.count()}@example.com", UserType.RESPONDENT)


@pytest.fixture
def provider():
    return make_user("provider-w18@example.com", UserType.SERVICE_PROVIDER)


@pytest.fixture
def survey(provider):
    """Published survey: a choice, a rating with a long text and a rating attention check."""
    survey = Survey.objects.create(provider=provider, title="W-18", status=SurveyStatus.PUBLISHED)
    choice = Question.objects.create(
        survey=survey,
        question_text="Pick one",
        question_type=QuestionType.MULTIPLE_CHOICE,
        order_index=0,
    )
    QuestionOption.objects.create(question=choice, option_text="A", order_index=0)
    Question.objects.create(
        survey=survey,
        question_text=LONG_TEXT,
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


def add_response(survey, elapsed_s=60, active_ms=None, excluded=False, gender=""):
    response = Response.objects.create(
        survey=survey, respondent=make_respondent(), is_excluded=excluded, snap_gender=gender
    )
    submitted_at = timezone.now() - timedelta(hours=1)
    Response.objects.filter(pk=response.pk).update(
        submitted_at=submitted_at, started_at=submitted_at - timedelta(seconds=elapsed_s)
    )
    if active_ms is not None:
        ResponseQuality.objects.create(
            response=response, survey=survey, active_ms=active_ms, signals_ok=True
        )
    return response


def add_draft(survey, hours_ago=0, answers=()):
    draft = ResponseDraft.objects.create(
        survey=survey, respondent=make_respondent(), answers=list(answers)
    )
    ResponseDraft.objects.filter(pk=draft.pk).update(
        updated_at=timezone.now() - timedelta(hours=hours_ago)
    )
    return draft


def dashboard(client, provider, survey, **params):
    client.force_login(provider)
    response = client.get(reverse("analysis:analytics_dashboard", args=[survey.survey_id]), params)
    assert response.status_code == 200
    return response.content.decode()


def card(content):
    start = content.index(MARKER)
    return content[start:content.index("<!-- Analytics charts -->")]


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html)).strip()


def table_rows(content):
    body = card(content).split("<tbody>", 1)[1].split("</tbody>", 1)[0]
    return [
        [text(cell) for cell in re.findall(r"<td>(.*?)</td>", row, re.S)]
        for row in re.findall(r"<tr>(.*?)</tr>", body, re.S)
    ]


def figure(content, name):
    match = re.search(rf"</span>{name}</span>\s*<strong>(\d+)</strong>", card(content))
    return int(match.group(1))


@pytest.fixture
def open_survey(survey):
    """5 responses (60 to 300 s; three with valid active times), 1 recent and 2 old drafts."""
    rating = survey.questions.get(order_index=1)
    for index, active_ms in enumerate((10_000, 20_000, 40_000, None, None), start=1):
        add_response(survey, elapsed_s=60 * index, active_ms=active_ms)
    add_draft(survey, hours_ago=0)
    add_draft(survey, hours_ago=30, answers=[{"question_id": rating.question_id, "rating_value": 2}])
    add_draft(survey, hours_ago=30)
    return survey


def test_the_card_shows_figures_rate_medians_and_rows(client, provider, open_survey):
    content = dashboard(client, provider, open_survey)
    panel = card(content)

    assert content.index("Response quality</h2>") < content.index(MARKER)
    assert TITLE in panel
    assert [figure(content, name) for name in ("Started", "Submitted", "In progress", "Stopped")] == [
        8,
        5,
        1,
        2,
    ]
    assert "<strong>63% of respondents who started have submitted.</strong>" in panel
    assert DEFINITION in panel
    assert (
        "Median answering time: 20 s (from 3 responses with valid timing data)." in panel
    )
    assert "Median time from first opening to sending: 3 min 0 s (from 5 responses)." in panel
    assert "Where respondents stopped" in panel
    assert (
        '<tr><th scope="col">Question</th><th scope="col">Stopped here</th>'
        '<th scope="col">Share</th></tr>'
    ) in panel
    assert table_rows(content) == [
        ["Before the first question", "1", "50%"],
        ["1 Pick one", "0", "0%"],
        [f"2 {LONG_TEXT[:80]}…", "1", "50%"],
        ["3 Choose 3 (attention check)", "0", "0%"],
    ]
    assert '<span class="completion-bar" aria-hidden="true"><span class="completion-bar__fill" style="width: 50%">' in panel
    assert FILTER_NOTE not in panel
    assert EXCLUDED_NOTE not in panel
    assert EMPTY not in panel
    assert "sent before start times were recorded" not in panel


def test_no_card_and_no_service_call_while_locked(client, provider, survey):
    for _ in range(4):
        add_response(survey)

    with patch.object(CompletionService, "get_completion") as get_completion:
        content = dashboard(client, provider, survey)

    get_completion.assert_not_called()
    assert MARKER not in content
    assert "Where respondents stopped" not in content


def test_the_filter_note_only_with_a_filter(client, provider, survey):
    for index in range(10):
        add_response(survey, gender="MALE" if index % 2 else "FEMALE")

    assert FILTER_NOTE not in card(dashboard(client, provider, survey))
    assert FILTER_NOTE in card(dashboard(client, provider, survey, filter="gender:MALE"))


def test_the_excluded_note_only_with_an_excluded_response(client, provider, survey):
    for _ in range(5):
        add_response(survey)
    assert EXCLUDED_NOTE not in card(dashboard(client, provider, survey))

    add_response(survey, excluded=True)
    assert EXCLUDED_NOTE in card(dashboard(client, provider, survey))


def test_the_empty_line_when_nothing_stopped(client, provider, survey):
    for _ in range(5):
        add_response(survey)
    add_draft(survey, hours_ago=1)

    panel = card(dashboard(client, provider, survey))

    assert EMPTY in panel
    assert "<table" not in panel
    assert "Median answering time: not available yet; no response has valid timing data." in panel


@pytest.mark.parametrize(
    ("ms", "label"),
    [
        (59_999, "59 s"),
        (60_000, "1 min 0 s"),
        (3_599_000, "59 min 59 s"),
        (3_600_000, "1 h 0 min"),
        (86_400_000, "1 d 0 h"),
    ],
)
def test_duration_label(ms, label):
    assert _duration_label(ms) == label
