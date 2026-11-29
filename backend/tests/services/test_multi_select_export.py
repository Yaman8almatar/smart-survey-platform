"""FR-17 Part A (TASK-69): a multiple-answer answer in the export (FR-14) and the response page (FR-07).

These tests run at the real threshold, services.disclosure.MIN_GROUP_SIZE (5 responses).
"""

import csv
import io
from datetime import datetime, timedelta
from itertools import count

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.core.models import Answer, AnswerSelection, Question, QuestionOption, Response, Survey, User
from core.enums import AccountStatus, QuestionType, SurveyStatus, UserType
from services.response_review_service import ResponseReviewService

pytestmark = pytest.mark.django_db

_emails = count()
BASE = timezone.make_aware(datetime(2026, 11, 20, 10, 0))


def make_user(user_type):
    return User.objects.create_user(
        email=f"fr17-export-{next(_emails)}@example.com",
        password="strong-password",
        name="Test User",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


@pytest.fixture
def built():
    """Five responses; response 1 ticks Late buses then Crowding, response 2 skips the question.

    Crowding is stored after Late buses in option_id but first in order_index.
    """
    provider = make_user(UserType.SERVICE_PROVIDER)
    survey = Survey.objects.create(provider=provider, title="Transport", status=SurveyStatus.PUBLISHED)
    question = Question.objects.create(
        survey=survey,
        question_text="What bothers you?",
        question_type=QuestionType.MULTI_SELECT,
        is_required=False,
        order_index=0,
    )
    late = QuestionOption.objects.create(question=question, option_text="Late buses", order_index=1)
    prices = QuestionOption.objects.create(question=question, option_text="Prices", order_index=2)
    crowding = QuestionOption.objects.create(question=question, option_text="Crowding", order_index=0)
    ticks = [[late, crowding], None, [prices], [crowding], [late]]
    for minutes, ticked in enumerate(ticks):
        response = Response.objects.create(survey=survey, respondent=make_user(UserType.RESPONDENT))
        Response.objects.filter(pk=response.pk).update(
            submitted_at=BASE + timedelta(minutes=minutes)
        )
        if ticked is not None:
            answer = Answer.objects.create(response=response, question=question)
            for option in ticked:
                AnswerSelection.objects.create(answer=answer, option=option)
    return provider, survey


def test_export_value_is_the_ticked_texts_in_option_order(built):
    provider, survey = built

    export = ResponseReviewService().export_responses(provider, survey.survey_id)

    assert export["questions"][0]["question_type"] == "MULTI_SELECT"
    values = [row["answers"][0]["value"] for row in export["rows"]]
    assert values == ["Crowding; Late buses", None, "Prices", "Crowding", "Late buses"]


def test_export_csv_cell_is_empty_when_skipped(client, built):
    provider, survey = built
    client.force_login(provider)

    response = client.get(reverse("analysis:response_export_csv", args=[survey.survey_id]))

    rows = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))
    cells = [row for row in rows if row and row[0] in {"1", "2"}]
    assert "Crowding; Late buses" in cells[0]
    assert "Crowding; Late buses" not in cells[1]
    assert "Late buses" not in cells[1]


def test_response_page_value(built):
    provider, survey = built
    service = ResponseReviewService()

    first = service.get_response(provider, survey.survey_id, 1)["answers"][0]
    second = service.get_response(provider, survey.survey_id, 2)["answers"][0]

    assert first["value"] == "Crowding; Late buses"
    assert first["answered"] is True
    assert second["value"] is None
    assert second["answered"] is False


def test_response_page_shows_the_joined_texts(client, built):
    provider, survey = built
    client.force_login(provider)

    content = client.get(
        reverse("analysis:response_detail", args=[survey.survey_id, 1])
    ).content.decode()

    assert "Crowding; Late buses" in content
