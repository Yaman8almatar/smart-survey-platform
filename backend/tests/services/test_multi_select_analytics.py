"""FR-17 Part A (TASK-69): results of a multiple-answer question, service and analytics card.

These tests run at the real threshold, services.disclosure.MIN_GROUP_SIZE (5).
"""

from itertools import count

import pytest
from django.urls import reverse

from apps.core.models import Answer, AnswerSelection, Question, QuestionOption, Response, Survey, User
from core.enums import AccountStatus, QuestionType, UserType
from services.analysis_service import AnalysisService

pytestmark = pytest.mark.django_db

_emails = count()
NOTE = (
    "Respondents could choose more than one answer, so the counts can add up to more than "
    "the number of respondents."
)


class FakeClient:
    model_id = "org/sentiment-model"

    def analyze_sentiment(self, text):
        raise AssertionError("Reading results must not call the analysis client.")


def create_user(user_type):
    return User.objects.create_user(
        email=f"fr17-results-{next(_emails)}@example.com",
        password="strong-password",
        name="Test User",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


def create_survey():
    provider = create_user(UserType.SERVICE_PROVIDER)
    survey = Survey.objects.create(provider=provider, title="Transport", description="D")
    question = Question.objects.create(
        survey=survey,
        question_text="What bothers you?",
        question_type=QuestionType.MULTI_SELECT,
        is_required=False,
        order_index=0,
    )
    options = [
        QuestionOption.objects.create(question=question, option_text=text, order_index=index)
        for index, text in enumerate(["Crowding", "Late buses", "Prices"])
    ]
    return provider, survey, question, options


def add_response(survey, question, ticked, excluded=False, **snapshot):
    """Store a response; ticked None stores no answer, [] an answer with no selection."""
    response = Response.objects.create(
        survey=survey,
        respondent=create_user(UserType.RESPONDENT),
        is_excluded=excluded,
        **snapshot,
    )
    if ticked is not None:
        answer = Answer.objects.create(response=response, question=question)
        for option in ticked:
            AnswerSelection.objects.create(answer=answer, option=option)
    return response


def build_gender_survey():
    """Male 6 tick Crowding and Late buses; Female 5 tick Late buses, 1 has an empty answer.

    One excluded response ticks every option and must not count.
    """
    provider, survey, question, (crowding, late, prices) = create_survey()
    for _ in range(6):
        add_response(survey, question, [crowding, late], snap_gender="MALE")
    for _ in range(5):
        add_response(survey, question, [late], snap_gender="FEMALE")
    add_response(survey, question, [], snap_gender="FEMALE")
    add_response(survey, question, [crowding, late, prices], excluded=True, snap_gender="MALE")
    return provider, survey, question


def summary_of(provider, survey, question, **kwargs):
    result = AnalysisService(analyzer=FakeClient()).get_survey_results(
        provider, survey.survey_id, **kwargs
    )
    return next(
        summary
        for summary in result["question_summaries"]
        if summary["question_id"] == question.question_id
    )


def test_counts_per_option_and_the_base():
    provider, survey, question = build_gender_survey()

    summary = summary_of(provider, survey, question)

    assert summary["chart_type"] == "bar"
    assert summary["question_type"] == "MULTI_SELECT"
    assert summary["labels"] == ["Crowding", "Late buses", "Prices"]
    assert summary["values"] == [6, 11, 0]
    assert summary["multiple_answers"] is True
    assert summary["answer_count"] == 11
    assert summary["too_few"] is False


def test_group_table_shares_are_over_the_row_answers():
    provider, survey, question = build_gender_survey()

    table = summary_of(provider, survey, question, group_by="gender")["group_table"]

    assert table == {
        "dimension": "gender",
        "enough": True,
        "rows": [
            {
                "label": "Male",
                "answers": 6,
                "shares": [
                    {"option": "Crowding", "count": 6, "share": 1.0},
                    {"option": "Late buses", "count": 6, "share": 1.0},
                    {"option": "Prices", "count": 0, "share": 0.0},
                ],
                "pooled": False,
            },
            {
                "label": "Female",
                "answers": 5,
                "shares": [
                    {"option": "Crowding", "count": 0, "share": 0.0},
                    {"option": "Late buses", "count": 5, "share": 1.0},
                    {"option": "Prices", "count": 0, "share": 0.0},
                ],
                "pooled": False,
            },
        ],
    }


def test_filter_covers_the_group_only():
    provider, survey, question = build_gender_survey()

    summary = summary_of(provider, survey, question, filter_key="gender:MALE")

    assert summary["values"] == [6, 6, 0]
    assert summary["answer_count"] == 6


def test_results_are_locked_below_five_responses():
    provider, survey, question, options = create_survey()
    for _ in range(4):
        add_response(survey, question, options[:2])

    result = AnalysisService(analyzer=FakeClient()).get_survey_results(provider, survey.survey_id)

    assert result["locked"] is True
    assert "question_summaries" not in result


def dashboard(client, provider, survey):
    client.force_login(provider)
    return client.get(
        reverse("analysis:analytics_dashboard", args=[survey.survey_id])
    ).content.decode()


def test_card_explains_the_counts_and_gives_the_base(client):
    provider, survey, _question = build_gender_survey()

    content = dashboard(client, provider, survey)

    assert NOTE in content
    assert "11 respondents answered this question." in content
    assert "Multiple answers" in content


def test_card_says_one_respondent(client):
    provider, survey, question, options = create_survey()
    add_response(survey, question, options[:1])
    for _ in range(4):
        add_response(survey, question, None)

    content = dashboard(client, provider, survey)

    assert "1 respondent answered this question." in content


def test_card_of_another_type_has_no_note(client):
    provider, survey, question, _options = create_survey()
    question.question_type = QuestionType.MULTIPLE_CHOICE
    question.save()
    for _ in range(5):
        add_response(survey, question, None)

    content = dashboard(client, provider, survey)

    assert NOTE not in content
