"""TASK-77: a survey's answers come back in the order the responses were sent."""

import datetime

import pytest
from django.utils import timezone

from apps.core.models import Answer, Question, Response, Survey, User
from core.enums import AccountStatus, QuestionType, SurveyStatus, UserType
from repositories.response_repository import ResponseRepository

pytestmark = pytest.mark.django_db


def make_user(email, user_type):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name="User",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


@pytest.fixture
def survey():
    provider = make_user("order-provider@example.com", UserType.SERVICE_PROVIDER)
    return Survey.objects.create(provider=provider, title="Order", status=SurveyStatus.PUBLISHED)


def add_response(survey, email, sent_minutes_ago):
    respondent = make_user(email, UserType.RESPONDENT)
    response = Response.objects.create(survey=survey, respondent=respondent)
    sent = timezone.now() - datetime.timedelta(minutes=sent_minutes_ago)
    Response.objects.filter(pk=response.pk).update(submitted_at=sent)
    return response


def test_answers_come_back_in_the_order_the_responses_were_sent(survey):
    question = Question.objects.create(
        survey=survey, question_text="Why?", question_type=QuestionType.OPEN_TEXT
    )
    # Saved first but sent last, so the primary keys disagree with the send order.
    last = add_response(survey, "last@example.com", sent_minutes_ago=1)
    first = add_response(survey, "first@example.com", sent_minutes_ago=30)
    middle = add_response(survey, "middle@example.com", sent_minutes_ago=10)
    for response, text in ((last, "third"), (middle, "second"), (first, "first")):
        Answer.objects.create(response=response, question=question, answer_value=text)

    answers = ResponseRepository().find_answers_by_survey_id(survey.survey_id)

    assert [a.answer_value for a in answers] == ["first", "second", "third"]


def test_answers_of_one_response_come_back_in_saving_order(survey):
    questions = [
        Question.objects.create(
            survey=survey,
            question_text=f"Q{index}",
            question_type=QuestionType.OPEN_TEXT,
            order_index=10 - index,
        )
        for index in range(3)
    ]
    response = add_response(survey, "one@example.com", sent_minutes_ago=5)
    for text, question in zip(("a", "b", "c"), reversed(questions)):
        Answer.objects.create(response=response, question=question, answer_value=text)

    answers = ResponseRepository().find_included_answers_by_survey_id(survey.survey_id)

    assert [a.answer_value for a in answers] == ["a", "b", "c"]
