"""FR-19: the Copy button, the templates page and the use-template action."""

import pytest
from django.contrib.messages import get_messages
from django.urls import reverse

from apps.core.models import Question, Survey, User
from core.enums import AccountStatus, QuestionType, SurveyStatus, UserType

pytestmark = pytest.mark.django_db

COPIED = (
    "Survey copied. This is a new draft: check the questions, set the schedule and submit it "
    "for review."
)
FROM_TEMPLATE = (
    "Draft created from the template. Edit the questions, set the targeting and submit it "
    "for review."
)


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
def provider_client(client, provider):
    client.force_login(provider)
    return client


def _messages(response):
    return [str(message) for message in get_messages(response.wsgi_request)]


def _newest_survey():
    return Survey.objects.order_by("-survey_id").first()


def test_list_shows_copy_on_every_row_and_new_from_template(provider_client, provider):
    for status in (SurveyStatus.DRAFT, SurveyStatus.PUBLISHED, SurveyStatus.CLOSED):
        Survey.objects.create(provider=provider, title=f"{status} survey", status=status)

    response = provider_client.get(reverse("surveys:survey_list"))

    html = response.content.decode()
    for survey in Survey.objects.all():
        assert f'action="{reverse("surveys:copy_survey", args=[survey.survey_id])}"' in html
    assert html.count('<i class="bi bi-copy me-1"></i>') == 3
    assert "New from template" in html
    assert f'href="{reverse("surveys:survey_templates")}"' in html


def test_post_copy_redirects_to_the_new_surveys_questions(provider_client, provider):
    source = Survey.objects.create(
        provider=provider, title="Campus", status=SurveyStatus.PUBLISHED
    )
    Question.objects.create(
        survey=source,
        question_text="Rate us",
        question_type=QuestionType.RATING_SCALE,
        order_index=0,
    )

    response = provider_client.post(reverse("surveys:copy_survey", args=[source.survey_id]))

    copy = _newest_survey()
    assert copy.survey_id != source.survey_id
    assert copy.title == "Copy of Campus"
    assert copy.status == SurveyStatus.DRAFT
    assert response.status_code == 302
    assert response.url == reverse("surveys:manage_questions", args=[copy.survey_id])
    assert COPIED in _messages(response)


def test_get_on_the_copy_url_is_not_allowed(provider_client, provider):
    source = Survey.objects.create(provider=provider, title="Campus")

    response = provider_client.get(reverse("surveys:copy_survey", args=[source.survey_id]))

    assert response.status_code == 405
    assert Survey.objects.count() == 1


def test_another_providers_survey_is_refused(provider_client):
    other = _make_user("other@example.com")
    source = Survey.objects.create(provider=other, title="Theirs")

    response = provider_client.post(reverse("surveys:copy_survey", args=[source.survey_id]))

    assert response.status_code == 302
    assert response.url == reverse("surveys:survey_list")
    assert "Only the survey owner can perform this action." in _messages(response)
    assert Survey.objects.count() == 1


def test_templates_page_lists_the_three_cards(provider_client):
    response = provider_client.get(reverse("surveys:survey_templates"))

    html = response.content.decode()
    assert response.status_code == 200
    assert "Start from a template" in html
    assert (
        "Each template creates a new draft that you can edit before you submit it for review."
        in html
    )
    for key, title, count in (
        ("course-feedback", "Course evaluation", 6),
        ("service-satisfaction", "Service satisfaction", 5),
        ("event-feedback", "Event feedback", 4),
    ):
        assert title in html
        assert f"{count} questions" in html
        assert f'action="{reverse("surveys:use_template", args=[key])}"' in html
    assert html.count("Use this template") == 3
    assert "Back to surveys" not in html


def test_templates_page_sends_a_respondent_away(client):
    client.force_login(_make_user("respondent@example.com", UserType.RESPONDENT))

    response = client.get(reverse("surveys:survey_templates"))

    assert response.status_code == 302
    assert response.url == reverse("users:login")


def test_post_use_redirects_to_the_new_drafts_questions(provider_client, provider):
    response = provider_client.post(reverse("surveys:use_template", args=["event-feedback"]))

    survey = _newest_survey()
    assert survey.provider_id == provider.user_id
    assert survey.title == "Event feedback"
    assert Question.objects.filter(survey=survey).count() == 4
    assert response.status_code == 302
    assert response.url == reverse("surveys:manage_questions", args=[survey.survey_id])
    assert FROM_TEMPLATE in _messages(response)


def test_an_unknown_template_goes_back_to_the_list(provider_client):
    response = provider_client.post(reverse("surveys:use_template", args=["no-such-template"]))

    assert response.status_code == 302
    assert response.url == reverse("surveys:survey_list")
    assert "Template not found." in _messages(response)
    assert not Survey.objects.exists()
