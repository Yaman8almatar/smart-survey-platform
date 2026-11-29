"""FR-17 Part A (TASK-69): the survey preview page and the multiple-answer type in the form."""

import re
from itertools import count

import pytest
from django.urls import reverse

from apps.core.models import Question, QuestionOption, Survey, User
from apps.surveys.forms import QuestionForm
from core.enums import AccountStatus, QuestionType, SurveyStatus, UserType

pytestmark = pytest.mark.django_db

_emails = count()
CAPTION = "This is how respondents see the questions in the app. Nothing you enter here is saved."
SHUFFLE_QUESTIONS = "Each respondent sees the questions in a different order."
SHUFFLE_OPTIONS = "Each respondent sees the answer options in a different order."
ATTENTION = "Attention check (only you see this label)"


def make_user(user_type=UserType.SERVICE_PROVIDER):
    return User.objects.create_user(
        email=f"fr17-preview-{next(_emails)}@example.com",
        password="strong-password",
        name="Test User",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


def add_question(survey, question_type, order, options=(), required=True, **fields):
    question = Question.objects.create(
        survey=survey,
        question_text=f"{question_type} question",
        question_type=question_type,
        is_required=required,
        order_index=order,
        **fields,
    )
    for index, text in enumerate(options):
        QuestionOption.objects.create(question=question, option_text=text, order_index=index)
    return question


@pytest.fixture
def provider():
    return make_user()


@pytest.fixture
def survey(provider):
    """One question of each type, stored out of creation order."""
    survey = Survey.objects.create(
        provider=provider, title="Transport", description="About the buses."
    )
    add_question(survey, QuestionType.OPEN_TEXT, 3, required=False)
    add_question(survey, QuestionType.MULTIPLE_CHOICE, 0, ("Yes", "No"), is_attention_check=True)
    add_question(survey, QuestionType.RATING_SCALE, 2)
    add_question(survey, QuestionType.MULTI_SELECT, 1, ("Crowding", "Late buses"))
    return survey


def url(survey):
    return reverse("surveys:preview_survey", args=[survey.survey_id])


def page(client, user, survey):
    client.force_login(user)
    return client.get(url(survey)).content.decode()


def test_owner_sees_the_title_caption_description_and_back_button(client, provider, survey):
    content = page(client, provider, survey)

    assert "Preview: Transport" in content
    assert CAPTION in content
    assert "About the buses." in content
    assert reverse("surveys:manage_questions", args=[survey.survey_id]) in content
    assert "Back to questions" in content
    assert SHUFFLE_QUESTIONS not in content
    assert SHUFFLE_OPTIONS not in content


def test_each_type_is_rendered_in_the_stored_order(client, provider, survey):
    content = page(client, provider, survey)

    headers = re.findall(r"Question (\d) · (Required|Optional)", content)
    assert headers == [("1", "Required"), ("2", "Required"), ("3", "Required"), ("4", "Optional")]
    order = [
        content.index(f"{question_type} question")
        for question_type in ("MULTIPLE_CHOICE", "MULTI_SELECT", "RATING_SCALE", "OPEN_TEXT")
    ]
    assert order == sorted(order)
    assert content.count('type="radio"') == 2
    assert content.count('type="checkbox"') == 2
    assert "Choose all that apply." in content
    assert re.findall(r'<button class="btn btn-outline-secondary" type="button" disabled>(\d)</button>', content) == [
        "1",
        "2",
        "3",
        "4",
        "5",
    ]
    assert content.count("<textarea") == 1


def test_every_input_is_disabled_and_labelled_and_nothing_posts(client, provider, survey):
    content = page(client, provider, survey)
    main = content.split('<section class="page-shell">', 1)[1]

    assert "<form" not in main
    inputs = re.findall(r"<(?:input|textarea)[^>]*>", main)
    assert len(inputs) == 5
    for tag in inputs:
        assert "disabled" in tag
        element_id = re.search(r'id="([^"]+)"', tag).group(1)
        assert f'for="{element_id}"' in main


def test_the_attention_label_is_on_the_attention_question_only(client, provider, survey):
    content = page(client, provider, survey)

    assert content.count(ATTENTION) == 1
    assert content.index(ATTENTION) < content.index("MULTI_SELECT question")


def test_both_shuffle_lines(client, provider, survey):
    survey.shuffle_questions = True
    survey.shuffle_options = True
    survey.save()

    content = page(client, provider, survey)

    assert SHUFFLE_QUESTIONS in content
    assert SHUFFLE_OPTIONS in content


def test_an_empty_survey(client, provider):
    empty = Survey.objects.create(provider=provider, title="Empty", description="")

    content = page(client, provider, empty)

    assert "This survey has no questions yet." in content


@pytest.mark.parametrize("status", [SurveyStatus.PUBLISHED, SurveyStatus.CLOSED])
def test_any_status_can_be_previewed(client, provider, survey, status):
    survey.status = status
    survey.save()

    client.force_login(provider)
    assert client.get(url(survey)).status_code == 200


def test_another_provider_gets_the_question_page_redirect(client, survey):
    other = make_user()
    client.force_login(other)

    preview = client.get(url(survey), follow=True)
    questions = client.get(
        reverse("surveys:manage_questions", args=[survey.survey_id]), follow=True
    )

    assert preview.redirect_chain == questions.redirect_chain
    assert preview.redirect_chain[0][0] == reverse("surveys:survey_list")
    assert [str(m) for m in preview.context["messages"]] == ["Survey not found."]
    assert [str(m) for m in questions.context["messages"]] == ["Survey not found."]


def test_logged_out_goes_to_login(client, survey):
    response = client.get(url(survey))

    assert response.status_code == 302
    assert response.url == reverse("users:login")


def test_question_page_links_to_the_preview(client, provider, survey):
    client.force_login(provider)

    content = client.get(
        reverse("surveys:manage_questions", args=[survey.survey_id])
    ).content.decode()

    assert f'href="{url(survey)}"' in content
    assert '<i class="bi bi-eye me-1" aria-hidden="true"></i>' in content


# The question form --------------------------------------------------------------------------


def form(question_type, options="Red\nBlue", **extra):
    return QuestionForm(
        data={
            "question_text": "Which?",
            "question_type": question_type,
            "order_index": "0",
            "options": options,
            **extra,
        }
    )


def test_form_offers_the_type_and_keeps_its_options():
    bound = form("MULTI_SELECT")

    assert ("MULTI_SELECT", "Multiple answers") in list(bound.fields["question_type"].choices)
    assert bound.is_valid(), bound.errors
    assert bound.cleaned_data["options"] == "Red\nBlue"
    assert bound.fields["options"].help_text == (
        "For multiple-choice and multiple-answer questions, enter one option per line."
    )


def test_form_refuses_an_attention_check_on_the_type():
    bound = form("MULTI_SELECT", is_attention_check="on", expected_option="0")

    assert not bound.is_valid()
    assert bound.errors["is_attention_check"] == [
        "Attention checks work on multiple-choice and rating questions."
    ]


def test_question_page_adds_a_multiple_answer_question(client, provider):
    draft = Survey.objects.create(provider=provider, title="Draft", description="")
    client.force_login(provider)

    response = client.post(
        reverse("surveys:manage_questions", args=[draft.survey_id]),
        {
            "question_text": "Pick any",
            "question_type": "MULTI_SELECT",
            "order_index": "0",
            "is_required": "on",
            "options": "Crowding\nLate buses",
        },
    )

    assert response.status_code == 302
    question = Question.objects.get(survey=draft)
    assert question.question_type == QuestionType.MULTI_SELECT
    assert list(question.options.values_list("option_text", flat=True)) == [
        "Crowding",
        "Late buses",
    ]
