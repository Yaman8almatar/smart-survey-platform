"""FR-17 Part A (TASK-69): multiple-answer questions through the REST API."""

import pytest

from apps.core.models import Answer, Question, QuestionOption
from core.enums import QuestionType

pytestmark = pytest.mark.django_db


@pytest.fixture
def multi(survey):
    """A required multiple-answer question added to the shared survey, with three options."""
    question = Question.objects.create(
        survey=survey,
        question_text="Pick any",
        question_type=QuestionType.MULTI_SELECT,
        is_required=True,
        order_index=3,
    )
    options = [
        QuestionOption.objects.create(question=question, option_text=text, order_index=index)
        for index, text in enumerate(["Crowding", "Late buses", "Prices"])
    ]
    return question, options


def base_answers(survey):
    choice = survey.questions.get(question_type=QuestionType.MULTIPLE_CHOICE)
    rating = survey.questions.get(question_type=QuestionType.RATING_SCALE)
    return [
        {"question_id": choice.question_id, "selected_option_id": choice.options.first().option_id},
        {"question_id": rating.question_id, "rating_value": 4},
    ]


def test_survey_detail_gives_the_type_and_its_options(authenticate, respondent, survey, multi):
    question, options = multi

    body = authenticate(respondent).get(f"/api/v1/surveys/{survey.survey_id}/").json()

    row = next(item for item in body["questions"] if item["id"] == question.question_id)
    assert row["type"] == "MULTI_SELECT"
    assert [option["id"] for option in row["options"]] == [o.option_id for o in options]
    assert [option["text"] for option in row["options"]] == ["Crowding", "Late buses", "Prices"]
    assert row["rating_values"] == []


def test_submit_with_selected_option_ids(authenticate, respondent, survey, multi):
    question, options = multi
    answers = base_answers(survey) + [
        {
            "question_id": question.question_id,
            "selected_option_ids": [options[0].option_id, options[2].option_id],
        }
    ]

    response = authenticate(respondent).post(
        f"/api/v1/surveys/{survey.survey_id}/responses/", {"answers": answers}, format="json"
    )

    assert response.status_code == 201, response.json()
    answer = Answer.objects.get(question=question)
    assert sorted(answer.selections.values_list("option_id", flat=True)) == [
        options[0].option_id,
        options[2].option_id,
    ]


def test_submit_with_a_foreign_option_is_400(authenticate, respondent, survey, multi):
    question, _options = multi
    foreign = survey.questions.get(question_type=QuestionType.MULTIPLE_CHOICE).options.first()
    answers = base_answers(survey) + [
        {"question_id": question.question_id, "selected_option_ids": [foreign.option_id]}
    ]

    response = authenticate(respondent).post(
        f"/api/v1/surveys/{survey.survey_id}/responses/", {"answers": answers}, format="json"
    )

    assert response.status_code == 400
    assert response.json()["error"] == {
        "code": "validation_error",
        "message": "Each selected option must belong to this question.",
    }
    assert not Answer.objects.exists()


def test_submit_with_a_non_list_is_400(authenticate, respondent, survey, multi):
    question, options = multi
    answers = base_answers(survey) + [
        {"question_id": question.question_id, "selected_option_ids": options[0].option_id}
    ]

    response = authenticate(respondent).post(
        f"/api/v1/surveys/{survey.survey_id}/responses/", {"answers": answers}, format="json"
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"


def test_draft_round_trip_keeps_selected_option_ids(authenticate, respondent, survey, multi):
    question, options = multi
    client = authenticate(respondent)
    sent = [{"question_id": question.question_id, "selected_option_ids": [options[1].option_id]}]

    saved = client.put(
        f"/api/v1/surveys/{survey.survey_id}/draft/", {"answers": sent}, format="json"
    )
    loaded = client.get(f"/api/v1/surveys/{survey.survey_id}/draft/")

    assert saved.status_code == 200, saved.json()
    assert saved.json()["answers"] == sent
    assert loaded.json()["answers"] == sent
