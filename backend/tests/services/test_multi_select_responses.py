"""FR-17 Part A (TASK-69): the multiple-answer question in the builder, submit and drafts."""

from itertools import count
from unittest.mock import patch

import pytest
from django.db import DatabaseError, IntegrityError, connection, transaction

from apps.core.models import (
    Answer,
    AnswerSelection,
    Question,
    QuestionOption,
    RespondentProfile,
    Response,
    ResponseDraft,
    Survey,
    TargetingCriteria,
    User,
)
from core.enums import (
    QUESTION_TYPE_LABELS,
    AccountStatus,
    Gender,
    QuestionType,
    SurveyStatus,
    UserType,
)
from core.exceptions import DuplicateResponse, ValidationError
from services import completion_rules, quality_rules
from services.expected_time import SECONDS_PER_QUESTION, expected_minutes
from services.question_service import QuestionService
from services.response_service import ResponseService
from services.survey_service import SurveyService

pytestmark = pytest.mark.django_db

_emails = count()
TICK_TEXTS = ["Crowding", "Late buses", "Prices", "Dirty seats"]


class FakeAnalysisService:
    def queue_open_text_answers(self, answers):
        pass


def make_user(user_type):
    return User.objects.create_user(
        email=f"fr17-service-{next(_emails)}@example.com",
        password="strong-password",
        name="Test User",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


def make_respondent():
    user = make_user(UserType.RESPONDENT)
    RespondentProfile.objects.create(
        user=user, age=30, gender=Gender.MALE, region="DAMASCUS", interests=["SPORTS"]
    )
    return user


def make_survey(provider, status=SurveyStatus.PUBLISHED, required=True, **flags):
    """A survey with one multiple-answer question of four options; returns (survey, question, options)."""
    survey = Survey.objects.create(
        provider=provider, title="Transport", description="D", status=status, **flags
    )
    TargetingCriteria.objects.create(survey=survey, regions=[])
    question = Question.objects.create(
        survey=survey,
        question_text="What bothers you?",
        question_type=QuestionType.MULTI_SELECT,
        is_required=required,
        order_index=0,
    )
    options = [
        QuestionOption.objects.create(question=question, option_text=text, order_index=index)
        for index, text in enumerate(TICK_TEXTS)
    ]
    return survey, question, options


@pytest.fixture
def provider():
    return make_user(UserType.SERVICE_PROVIDER)


@pytest.fixture
def respondent():
    return make_respondent()


@pytest.fixture
def service():
    return ResponseService(analysis_service=FakeAnalysisService())


def ids(options, *positions):
    return [options[position].option_id for position in positions]


def test_type_and_label():
    assert QuestionType.MULTI_SELECT == "MULTI_SELECT"
    assert QuestionType.MULTI_SELECT.label == "Multi Select"
    assert QUESTION_TYPE_LABELS[QuestionType.MULTI_SELECT] == "Multiple answers"


# Submit -------------------------------------------------------------------------------------


@pytest.mark.parametrize("positions", [(0,), (0, 1, 3)])
@pytest.mark.parametrize("required", [True, False])
def test_submit_stores_one_answer_and_its_selections(
    provider, respondent, service, positions, required
):
    survey, question, options = make_survey(provider, required=required)

    response = service.submit_response(
        respondent,
        survey.survey_id,
        [{"question_id": question.question_id, "selected_option_ids": ids(options, *positions)}],
    )

    answer = Answer.objects.get(response=response, question=question)
    assert answer.selected_option_id is None
    assert answer.rating_value is None
    assert answer.answer_value is None
    assert sorted(answer.selections.values_list("option_id", flat=True)) == sorted(
        ids(options, *positions)
    )


@pytest.mark.parametrize("value", [None, []])
def test_optional_question_with_no_ticks_stores_no_answer(provider, respondent, service, value):
    survey, question, _options = make_survey(provider, required=False)

    response = service.submit_response(
        respondent,
        survey.survey_id,
        [{"question_id": question.question_id, "selected_option_ids": value}],
    )

    assert not Answer.objects.filter(response=response).exists()
    assert not AnswerSelection.objects.exists()


def test_optional_question_left_out_stores_no_answer(provider, respondent, service):
    survey, _question, _options = make_survey(provider, required=False)

    response = service.submit_response(respondent, survey.survey_id, [])

    assert not Answer.objects.filter(response=response).exists()


@pytest.mark.parametrize("value", [None, []])
def test_required_question_with_no_ticks_is_refused(provider, respondent, service, value):
    survey, question, _options = make_survey(provider, required=True)

    with pytest.raises(
        ValidationError, match=r"^Multiple-answer questions need at least one selected option\.$"
    ):
        service.submit_response(
            respondent,
            survey.survey_id,
            [{"question_id": question.question_id, "selected_option_ids": value}],
        )
    assert not Response.objects.exists()


@pytest.mark.parametrize(
    "extra, message",
    [
        ({"answer_value": "Text"}, r"^Multiple-answer questions must not use answer_value\.$"),
        ({"rating_value": 3}, r"^Multiple-answer questions must not use rating_value\.$"),
        (
            {"selected_option_id": "FIRST"},
            r"^Multiple-answer questions must not use selected_option_id\.$",
        ),
        ({"selected_option_ids": "SCALAR"}, r"^selected_option_ids must be a list of option ids\.$"),
        ({"selected_option_ids": ["1"]}, r"^selected_option_ids must be a list of option ids\.$"),
        ({"selected_option_ids": [True]}, r"^selected_option_ids must be a list of option ids\.$"),
        (
            {"selected_option_ids": "FOREIGN"},
            r"^Each selected option must belong to this question\.$",
        ),
        ({"selected_option_ids": "TWICE"}, r"^Select each option only once\.$"),
    ],
)
@pytest.mark.parametrize("call", ["submit", "draft"])
def test_each_refusal_has_its_message(provider, respondent, service, extra, message, call):
    survey, question, options = make_survey(provider, required=False)
    foreign_survey, _foreign_question, foreign_options = make_survey(provider)
    entry = {"question_id": question.question_id, "selected_option_ids": ids(options, 0)}
    for key, value in extra.items():
        if value in ("FIRST", "SCALAR"):
            value = options[0].option_id
        elif value == "FOREIGN":
            value = [options[0].option_id, foreign_options[0].option_id]
        elif value == "TWICE":
            value = [options[1].option_id, options[1].option_id]
        entry[key] = value

    with pytest.raises(ValidationError, match=message):
        if call == "submit":
            service.submit_response(respondent, survey.survey_id, [entry])
        else:
            service.save_draft(respondent, survey.survey_id, [entry])
    assert not Response.objects.exists()
    assert not ResponseDraft.objects.exists()


@pytest.mark.parametrize(
    "question_type, message",
    [
        (QuestionType.MULTIPLE_CHOICE, r"^Multiple-choice answers must not use selected_option_ids\.$"),
        (QuestionType.RATING_SCALE, r"^Rating-scale answers must not use selected_option_ids\.$"),
        (QuestionType.OPEN_TEXT, r"^Open-text answers must not use selected_option_ids\.$"),
    ],
)
def test_other_types_refuse_selected_option_ids(
    provider, respondent, service, question_type, message
):
    survey, _question, options = make_survey(provider, required=False)
    other = Question.objects.create(
        survey=survey,
        question_text="Other",
        question_type=question_type,
        is_required=False,
        order_index=1,
    )

    with pytest.raises(ValidationError, match=message):
        service.submit_response(
            respondent,
            survey.survey_id,
            [{"question_id": other.question_id, "selected_option_ids": ids(options, 0)}],
        )


def test_a_failing_selection_save_leaves_no_response(provider, respondent, service):
    survey, question, options = make_survey(provider)

    with patch.object(
        AnswerSelection.objects, "bulk_create", side_effect=DatabaseError("selection failed")
    ):
        with pytest.raises(DatabaseError):
            service.submit_response(
                respondent,
                survey.survey_id,
                [{"question_id": question.question_id, "selected_option_ids": ids(options, 0, 1)}],
            )

    assert not Response.objects.exists()
    assert not Answer.objects.exists()
    assert not AnswerSelection.objects.exists()


def test_second_submit_is_a_duplicate(provider, respondent, service):
    survey, question, options = make_survey(provider)
    answers = [{"question_id": question.question_id, "selected_option_ids": ids(options, 0)}]
    service.submit_response(respondent, survey.survey_id, answers)

    with pytest.raises(DuplicateResponse):
        service.submit_response(respondent, survey.survey_id, answers)
    assert AnswerSelection.objects.count() == 1


# Drafts -------------------------------------------------------------------------------------


@pytest.mark.parametrize("positions", [(), (2,), (0, 1, 3)])
def test_draft_keeps_selected_option_ids(provider, respondent, service, positions):
    survey, question, options = make_survey(provider)
    sent = ids(options, *positions)

    draft = service.save_draft(
        respondent,
        survey.survey_id,
        [{"question_id": question.question_id, "selected_option_ids": sent}],
    )

    assert draft.answers == [{"question_id": question.question_id, "selected_option_ids": sent}]


def test_draft_drops_a_null_selected_option_ids(provider, respondent, service):
    survey, question, _options = make_survey(provider)

    draft = service.save_draft(
        respondent,
        survey.survey_id,
        [{"question_id": question.question_id, "selected_option_ids": None}],
    )

    assert draft.answers == [{"question_id": question.question_id}]


# Builder rules ------------------------------------------------------------------------------


def make_draft(provider):
    survey = Survey.objects.create(provider=provider, title="Draft", description="D")
    TargetingCriteria.objects.create(survey=survey, regions=[])
    return survey


def test_builder_saves_the_options_of_a_multiple_answer_question(provider):
    survey = make_draft(provider)

    question = QuestionService().add_question_with_options(
        provider, survey.survey_id, "Pick any", QuestionType.MULTI_SELECT, True, 0, "A\n B \n\nC"
    )

    assert list(question.options.values_list("option_text", "order_index")) == [
        ("A", 0),
        ("B", 1),
        ("C", 2),
    ]


def test_options_on_another_type_use_the_new_message(provider):
    survey = make_draft(provider)

    with pytest.raises(
        ValidationError,
        match=r"^Options are only allowed for multiple-choice and multiple-answer questions\.$",
    ):
        QuestionService().add_question_with_options(
            provider, survey.survey_id, "Rate", QuestionType.RATING_SCALE, True, 0, ["A", "B"]
        )
    assert not Question.objects.filter(survey=survey).exists()


def test_a_multiple_answer_question_cannot_be_an_attention_check(provider):
    survey = make_draft(provider)

    with pytest.raises(
        ValidationError, match=r"^Attention checks work on multiple-choice and rating questions\.$"
    ):
        QuestionService().add_question_with_options(
            provider,
            survey.survey_id,
            "Pick any",
            QuestionType.MULTI_SELECT,
            True,
            0,
            ["A", "B"],
            is_attention_check=True,
            expected_option_index=0,
        )


def test_publish_check_needs_two_options(provider):
    survey, question, options = make_survey(provider, status=SurveyStatus.DRAFT)
    for option in options[1:]:
        option.delete()

    with pytest.raises(
        ValidationError,
        match=(
            r"^Multiple-choice and multiple-answer questions need at least two options "
            r"before publishing\.$"
        ),
    ):
        SurveyService().submit_for_review(provider, survey.survey_id)

    QuestionOption.objects.create(question=question, option_text="Second", order_index=1)
    SurveyService().submit_for_review(provider, survey.survey_id)
    survey.refresh_from_db()
    assert survey.status == SurveyStatus.PENDING_REVIEW


def test_options_of_the_type_are_shuffled_under_fr16(provider):
    survey, question, options = make_survey(provider, shuffle_options=True)
    stored = [option.option_id for option in options]
    orders = set()
    for _ in range(10):
        form = QuestionService().get_response_form(make_respondent(), survey.survey_id)
        row = form["questions"][0]
        order = [option["option_id"] for option in row["options"]]
        assert sorted(order) == sorted(stored)
        assert row["question_type"] == QuestionType.MULTI_SELECT
        orders.add(tuple(order))

    assert len(orders) > 1


def test_options_keep_their_order_without_shuffle(provider, respondent):
    survey, _question, options = make_survey(provider)

    row = QuestionService().get_response_form(respondent, survey.survey_id)["questions"][0]

    assert [option["option_id"] for option in row["options"]] == [o.option_id for o in options]


# Quality, expected time, completion ---------------------------------------------------------


def test_the_type_is_a_closed_question_for_quality():
    assert "MULTI_SELECT" in quality_rules.CLOSED_QUESTION_TYPES


def test_expected_time_counts_twelve_seconds_per_multiple_answer_question():
    assert SECONDS_PER_QUESTION["MULTI_SELECT"] == 12
    # 10 x 12 s = 120 s.
    assert expected_minutes({"MULTI_SELECT": 10}, []) == 2


def test_eligible_item_estimate_reads_the_multiple_answer_count(provider, respondent):
    survey, question, _options = make_survey(provider)
    for index in range(1, 10):
        Question.objects.create(
            survey=survey,
            question_text=f"More {index}",
            question_type=QuestionType.MULTI_SELECT,
            is_required=False,
            order_index=index,
        )

    items = SurveyService().get_eligible_survey_items(respondent)

    item = next(item for item in items if item["survey"].survey_id == survey.survey_id)
    assert item["question_count"] == 10
    assert item["survey"].multi_count == 10
    assert item["expected_minutes"] == 2


def test_completion_counts_an_entry_with_selections_as_reached():
    reached = completion_rules.reached_question_ids(
        [],
        [
            {"question_id": 1, "selected_option_ids": [7, 9]},
            {"question_id": 2, "selected_option_ids": []},
            {"question_id": 3, "selected_option_ids": None},
        ],
    )

    assert reached == {1}


# Model --------------------------------------------------------------------------------------


def test_selection_table_and_its_unique_pair(provider, respondent):
    survey, question, options = make_survey(provider)
    response = Response.objects.create(survey=survey, respondent=respondent)
    answer = Answer.objects.create(response=response, question=question)
    AnswerSelection.objects.create(answer=answer, option=options[0])

    assert AnswerSelection._meta.db_table == "answer_selections"
    assert "answer_selections" in connection.introspection.table_names()
    with pytest.raises(IntegrityError, match="unique_selection_per_answer_option"):
        with transaction.atomic():
            AnswerSelection.objects.create(answer=answer, option=options[0])


def test_selections_go_with_their_answer(provider, respondent):
    survey, question, options = make_survey(provider)
    response = Response.objects.create(survey=survey, respondent=respondent)
    answer = Answer.objects.create(response=response, question=question)
    AnswerSelection.objects.create(answer=answer, option=options[0])
    AnswerSelection.objects.create(answer=answer, option=options[1])

    answer.delete()

    assert not AnswerSelection.objects.exists()
