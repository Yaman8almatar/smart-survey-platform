"""TASK-75 (FR-17 builder): numbering, next position, options box by type, straight to targeting."""

import pytest
from django.urls import reverse

from apps.core.models import Question, Survey, TargetingCriteria, User
from core.enums import AccountStatus, QuestionType, SurveyStatus, UserType

pytestmark = pytest.mark.django_db


@pytest.fixture
def provider():
    return User.objects.create_user(
        email="builder@example.com",
        password="strong-password",
        name="Builder",
        user_type=UserType.SERVICE_PROVIDER,
        account_status=AccountStatus.ACTIVE,
    )


def make_survey(provider, status=SurveyStatus.DRAFT):
    survey = Survey.objects.create(provider=provider, title="Builder", status=status)
    TargetingCriteria.objects.create(survey=survey)
    return survey


def add(survey, text, order):
    return Question.objects.create(
        survey=survey,
        question_text=text,
        question_type=QuestionType.OPEN_TEXT,
        order_index=order,
    )


@pytest.fixture
def survey(provider):
    return make_survey(provider)


@pytest.fixture
def provider_client(client, provider):
    client.force_login(provider)
    return client


def url(survey):
    return reverse("surveys:manage_questions", args=[survey.survey_id])


def post_question(provider_client, survey, text, **data):
    payload = {"question_text": text, "question_type": "OPEN_TEXT", **data}
    return provider_client.post(url(survey), payload)


def test_the_page_has_no_order_input(provider_client, survey):
    html = provider_client.get(url(survey)).content.decode()

    assert 'name="order_index"' not in html


def test_new_questions_go_to_the_end_by_themselves(provider_client, survey):
    post_question(provider_client, survey, "First")
    post_question(provider_client, survey, "Second")

    orders = dict(Question.objects.filter(survey=survey).values_list("question_text", "order_index"))
    assert orders == {"First": 0, "Second": 1}


def test_a_posted_order_is_ignored(provider_client, survey):
    post_question(provider_client, survey, "First", order_index="-3")

    assert Question.objects.get(survey=survey).order_index == 0


def test_after_a_question_with_order_five_the_next_gets_six(provider_client, survey):
    add(survey, "Old", 5)

    post_question(provider_client, survey, "New")

    assert Question.objects.get(survey=survey, question_text="New").order_index == 6


def test_the_list_numbers_one_two_in_the_order_shown(provider_client, survey):
    add(survey, "Alpha question", 4)
    add(survey, "Beta question", 9)

    html = " ".join(provider_client.get(url(survey)).content.decode().split())

    assert "1. Alpha question" in html
    assert "2. Beta question" in html
    assert "4. Alpha question" not in html


def test_the_options_box_is_hidden_for_a_posted_open_text_form_with_an_error(
    provider_client, survey
):
    response = post_question(provider_client, survey, "")

    html = response.content.decode()
    assert "data-option-builder hidden" in html


def test_the_options_box_shows_for_a_multiple_choice_form(provider_client, survey):
    response = post_question(provider_client, survey, "", question_type="MULTIPLE_CHOICE")

    html = response.content.decode()
    assert "data-option-builder>" in html
    assert "data-option-builder hidden" not in html


def test_the_options_box_shows_on_a_fresh_form(provider_client, survey):
    html = provider_client.get(url(survey)).content.decode()

    assert "data-option-builder>" in html


def test_next_targeting_shows_on_a_draft_with_a_question(provider_client, survey):
    add(survey, "Only", 0)

    html = provider_client.get(url(survey)).content.decode()

    targeting = reverse("surveys:targeting_criteria", args=[survey.survey_id])
    assert "Next: targeting" in html
    assert f'href="{targeting}"' in html
    assert "bi-bullseye" in html
    assert html.index("Next: targeting") < html.index("Preview")
    assert "Done adding questions?" in html
    assert "Set the targeting" in html


def test_next_targeting_is_absent_on_a_draft_without_questions(provider_client, survey):
    html = provider_client.get(url(survey)).content.decode()

    assert "Next: targeting" not in html
    assert "Done adding questions?" not in html


def test_next_targeting_is_absent_on_a_published_survey(provider_client, provider):
    published = make_survey(provider, SurveyStatus.PUBLISHED)
    add(published, "Only", 0)

    html = provider_client.get(url(published)).content.decode()

    assert "Next: targeting" not in html
    assert "Done adding questions?" not in html
