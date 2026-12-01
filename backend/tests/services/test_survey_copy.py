"""FR-19: SurveyService.copy_survey copies an owned survey into a new draft."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.core.models import (
    Question,
    QuestionOption,
    Response,
    Survey,
    TargetingCriteria,
    User,
)
from core.enums import AccountStatus, Gender, QuestionType, SurveyStatus, UserType
from core.exceptions import UnauthorizedAction
from services.survey_service import SurveyService

pytestmark = pytest.mark.django_db


def _make_user(email, user_type=UserType.SERVICE_PROVIDER):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name="Test User",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


@pytest.fixture
def provider():
    return _make_user("provider@example.com")


@pytest.fixture
def respondent():
    return _make_user("respondent@example.com", UserType.RESPONDENT)


def _question(survey, text, question_type, order_index, options=(), **fields):
    question = Question.objects.create(
        survey=survey,
        question_text=text,
        question_type=question_type,
        is_required=fields.pop("is_required", True),
        order_index=order_index,
        **fields,
    )
    saved = [
        QuestionOption.objects.create(question=question, option_text=option, order_index=index)
        for index, option in enumerate(options)
    ]
    return question, saved


@pytest.fixture
def source(provider, respondent):
    """A published survey with every question type, two attention checks and a schedule."""
    now = timezone.now()
    today = timezone.localdate()
    survey = Survey.objects.create(
        provider=provider,
        title="Campus life",
        description="About campus life",
        status=SurveyStatus.PUBLISHED,
        shuffle_questions=True,
        shuffle_options=True,
        opens_on=today,
        closes_on=today + timedelta(days=30),
        target_responses=50,
        invite_token="token-123",
        submitted_at=now,
        reviewed_at=now,
        reviewed_by=provider,
        published_at=now,
        reach_at_publish=12,
    )
    # Created out of order, so the copy must follow order_index, not the primary key.
    _question(survey, "Comments", QuestionType.OPEN_TEXT, 3, is_required=False)
    check, options = _question(
        survey, "Pick B", QuestionType.MULTIPLE_CHOICE, 0, options=("A", "B", "C"),
        is_attention_check=True,
    )
    check.expected_option = options[1]
    check.save()
    _question(
        survey, "Choose 3", QuestionType.RATING_SCALE, 1,
        is_attention_check=True, expected_rating=3,
    )
    _question(
        survey, "Which apply?", QuestionType.MULTI_SELECT, 2, options=("X", "Y"),
        is_required=False,
    )
    TargetingCriteria.objects.create(
        survey=survey,
        gender=Gender.FEMALE,
        age_min=18,
        age_max=34,
        regions=["DAMASCUS", "ALEPPO"],
        education_levels=["BACHELOR"],
        occupations=["STUDENT"],
        marital_statuses=["SINGLE"],
        interests=["SPORTS", "TECHNOLOGY"],
    )
    Response.objects.create(survey=survey, respondent=respondent)
    return survey


def _snapshot(survey):
    """Return the questions, options, expected answers and criteria of a survey."""
    questions = []
    for question in Question.objects.filter(survey=survey).order_by("order_index"):
        options = list(question.options.order_by("order_index"))
        expected_position = next(
            (i for i, option in enumerate(options) if option.option_id == question.expected_option_id),
            None,
        )
        questions.append(
            (
                question.question_text,
                question.question_type,
                question.is_required,
                question.order_index,
                question.is_attention_check,
                question.expected_rating,
                expected_position,
                [(option.option_text, option.order_index) for option in options],
            )
        )
    criteria = TargetingCriteria.objects.filter(survey=survey).values(
        "gender",
        "age_min",
        "age_max",
        "regions",
        "education_levels",
        "occupations",
        "marital_statuses",
        "interests",
    ).first()
    return questions, criteria


def test_copy_is_a_new_draft_with_the_same_content(provider, source):
    before = _snapshot(source)

    copy = SurveyService().copy_survey(provider, source.survey_id)

    copy = Survey.objects.get(pk=copy.survey_id)
    assert copy.survey_id != source.survey_id
    assert copy.provider_id == provider.user_id
    assert copy.status == SurveyStatus.DRAFT
    assert copy.title == "Copy of Campus life"
    assert copy.description == "About campus life"
    assert copy.shuffle_questions is True
    assert copy.shuffle_options is True
    assert _snapshot(copy) == before
    assert before[0][0][6] == 1  # the expected option is the second one
    assert [q[1] for q in before[0]] == [
        QuestionType.MULTIPLE_CHOICE,
        QuestionType.RATING_SCALE,
        QuestionType.MULTI_SELECT,
        QuestionType.OPEN_TEXT,
    ]


def test_copy_points_the_expected_option_at_its_own_new_option(provider, source):
    copy = SurveyService().copy_survey(provider, source.survey_id)

    check = Question.objects.get(survey_id=copy.survey_id, order_index=0)
    assert check.expected_option.question_id == check.question_id
    assert check.expected_option.option_text == "B"


def test_copy_leaves_out_the_schedule_review_and_responses(provider, source):
    copy = SurveyService().copy_survey(provider, source.survey_id)

    copy = Survey.objects.get(pk=copy.survey_id)
    assert copy.opens_on is None
    assert copy.closes_on is None
    assert copy.target_responses is None
    assert copy.invite_token is None
    assert copy.submitted_at is None
    assert copy.reviewed_at is None
    assert copy.reviewed_by is None
    assert copy.rejection_reason == ""
    assert copy.published_at is None
    assert copy.closed_at is None
    assert copy.reach_at_publish is None
    assert not Response.objects.filter(survey_id=copy.survey_id).exists()


def test_copy_leaves_the_source_unchanged(provider, source):
    before = _snapshot(source)
    fields = Survey.objects.filter(pk=source.survey_id).values().get()

    SurveyService().copy_survey(provider, source.survey_id)

    assert _snapshot(source) == before
    assert Survey.objects.filter(pk=source.survey_id).values().get() == fields
    assert Response.objects.filter(survey=source).count() == 1


def test_a_260_character_copy_title_is_cut_to_255_characters(provider):
    # A stored title has at most 255 characters, so "Copy of " + 252 is the 260-character case.
    survey = Survey.objects.create(provider=provider, title="T" * 252)

    copy = SurveyService().copy_survey(provider, survey.survey_id)

    assert len("Copy of " + survey.title) == 260
    assert len(copy.title) == 255
    assert copy.title == ("Copy of " + "T" * 252)[:255]
    assert Survey.objects.get(pk=copy.survey_id).title == copy.title


def test_a_source_without_criteria_gives_a_copy_without_criteria(provider):
    survey = Survey.objects.create(provider=provider, title="Plain")

    copy = SurveyService().copy_survey(provider, survey.survey_id)

    assert not TargetingCriteria.objects.filter(survey_id=copy.survey_id).exists()


def test_another_providers_survey_is_refused(source):
    other = _make_user("other@example.com")
    count = Survey.objects.count()

    with pytest.raises(UnauthorizedAction):
        SurveyService().copy_survey(other, source.survey_id)

    assert Survey.objects.count() == count


def test_a_respondent_is_refused(respondent, source):
    count = Survey.objects.count()

    with pytest.raises(UnauthorizedAction):
        SurveyService().copy_survey(respondent, source.survey_id)

    assert Survey.objects.count() == count
