"""FR-17 Part A (TASK-69): moving a question up or down on a draft survey."""

from itertools import count

import pytest
from django.urls import reverse

from apps.core.models import Question, Survey, User
from core.enums import AccountStatus, QuestionType, SurveyStatus, UserType
from core.exceptions import NotEditable, UnauthorizedAction, ValidationError
from services.question_service import QuestionService

pytestmark = pytest.mark.django_db

_emails = count()


def make_user(user_type=UserType.SERVICE_PROVIDER):
    return User.objects.create_user(
        email=f"fr17-move-{next(_emails)}@example.com",
        password="strong-password",
        name="Test User",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


def make_survey(provider, order_values=(0, 1, 2), status=SurveyStatus.DRAFT):
    survey = Survey.objects.create(provider=provider, title="Draft", description="D", status=status)
    questions = [
        Question.objects.create(
            survey=survey,
            question_text=f"Q{index}",
            question_type=QuestionType.OPEN_TEXT,
            order_index=value,
        )
        for index, value in enumerate(order_values)
    ]
    return survey, questions


def stored(survey):
    """Return (text, order_index) in the stored order."""
    return list(
        Question.objects.filter(survey=survey)
        .order_by("order_index", "question_id")
        .values_list("question_text", "order_index")
    )


@pytest.fixture
def provider():
    return make_user()


def test_move_up_swaps_with_the_one_above(provider):
    survey, (_q0, _q1, q2) = make_survey(provider)

    QuestionService().move_question(provider, q2.question_id, "up")

    assert stored(survey) == [("Q0", 0), ("Q2", 1), ("Q1", 2)]


def test_move_down_swaps_with_the_one_below(provider):
    survey, (q0, _q1, _q2) = make_survey(provider)

    QuestionService().move_question(provider, q0.question_id, "down")

    assert stored(survey) == [("Q1", 0), ("Q0", 1), ("Q2", 2)]


def test_first_up_and_last_down_change_nothing(provider):
    survey, (q0, _q1, q2) = make_survey(provider)

    QuestionService().move_question(provider, q0.question_id, "up")
    QuestionService().move_question(provider, q2.question_id, "down")

    assert stored(survey) == [("Q0", 0), ("Q1", 1), ("Q2", 2)]


def test_equal_order_values_are_renumbered(provider):
    survey, (_q0, q1, _q2) = make_survey(provider, order_values=(5, 5, 5))

    QuestionService().move_question(provider, q1.question_id, "up")

    assert stored(survey) == [("Q1", 0), ("Q0", 1), ("Q2", 2)]


def test_an_unknown_direction_is_refused(provider):
    survey, (q0, _q1, _q2) = make_survey(provider)

    with pytest.raises(ValidationError, match=r"^Direction must be up or down\.$"):
        QuestionService().move_question(provider, q0.question_id, "left")
    assert stored(survey) == [("Q0", 0), ("Q1", 1), ("Q2", 2)]


@pytest.mark.parametrize("status", [SurveyStatus.PENDING_REVIEW, SurveyStatus.PUBLISHED])
def test_a_survey_that_is_not_a_draft_is_refused(provider, status):
    survey, (q0, _q1, _q2) = make_survey(provider, status=status)

    with pytest.raises(NotEditable):
        QuestionService().move_question(provider, q0.question_id, "down")
    assert stored(survey) == [("Q0", 0), ("Q1", 1), ("Q2", 2)]


def test_another_provider_is_refused(provider):
    survey, (q0, _q1, _q2) = make_survey(provider)

    with pytest.raises(UnauthorizedAction):
        QuestionService().move_question(make_user(), q0.question_id, "down")
    assert stored(survey) == [("Q0", 0), ("Q1", 1), ("Q2", 2)]


# The view ------------------------------------------------------------------------------------


def move_url(survey, question):
    return reverse("surveys:move_question", args=[survey.survey_id, question.question_id])


def test_post_moves_and_redirects_to_the_question_page(client, provider):
    survey, (q0, _q1, _q2) = make_survey(provider)
    client.force_login(provider)

    response = client.post(move_url(survey, q0), {"direction": "down"})

    assert response.status_code == 302
    assert response.url == reverse("surveys:manage_questions", args=[survey.survey_id])
    assert stored(survey) == [("Q1", 0), ("Q0", 1), ("Q2", 2)]


def test_get_is_405(client, provider):
    survey, (q0, _q1, _q2) = make_survey(provider)
    client.force_login(provider)

    assert client.get(move_url(survey, q0)).status_code == 405


def test_logged_out_post_goes_to_login(client, provider):
    survey, (q0, _q1, _q2) = make_survey(provider)

    response = client.post(move_url(survey, q0), {"direction": "down"})

    assert response.url == reverse("users:login")
    assert stored(survey) == [("Q0", 0), ("Q1", 1), ("Q2", 2)]


def test_another_provider_post_changes_nothing(client, provider):
    survey, (q0, _q1, _q2) = make_survey(provider)
    client.force_login(make_user())

    client.post(move_url(survey, q0), {"direction": "down"})

    assert stored(survey) == [("Q0", 0), ("Q1", 1), ("Q2", 2)]


def test_post_needs_the_csrf_token(provider):
    from django.test import Client

    survey, (q0, _q1, _q2) = make_survey(provider)
    csrf_client = Client(enforce_csrf_checks=True)
    csrf_client.force_login(provider)

    assert csrf_client.post(move_url(survey, q0), {"direction": "down"}).status_code == 403


def test_page_shows_move_buttons_on_a_draft(client, provider):
    survey, (q0, q1, q2) = make_survey(provider)
    client.force_login(provider)

    content = client.get(
        reverse("surveys:manage_questions", args=[survey.survey_id])
    ).content.decode()

    assert content.count("Move up") == 2
    assert content.count("Move down") == 2
    assert content.count('<input type="hidden" name="direction" value="up">') == 2
    assert content.count('<input type="hidden" name="direction" value="down">') == 2
    assert content.count('<svg class="question-move-icon" aria-hidden="true"') == 4
    # The first question has no Move up, the last no Move down.
    assert content.count(f'action="{move_url(survey, q0)}"') == 1
    assert content.count(f'action="{move_url(survey, q1)}"') == 2
    assert content.count(f'action="{move_url(survey, q2)}"') == 1


def test_page_shows_no_move_button_when_not_a_draft(client, provider):
    survey, _questions = make_survey(provider, status=SurveyStatus.PUBLISHED)
    client.force_login(provider)

    content = client.get(
        reverse("surveys:manage_questions", args=[survey.survey_id])
    ).content.decode()

    assert "Move up" not in content
    assert "Move down" not in content
