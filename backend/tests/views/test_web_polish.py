"""TASK-79: one analytics tab group, IBM Plex Sans Arabic, no back links that repeat the
sidebar or the tabs, and one confirm dialog for deleting a question or a survey."""

import re
from pathlib import Path

import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse

from apps.core.models import Question, Survey, TargetingCriteria, User
from core.enums import AccountStatus, QuestionType, UserType
from tests.views.test_response_pages_view import add_responses, make_survey

ARABIC_FILES = [f"files/ibm-plex-sans-arabic-{weight}-arabic.woff2" for weight in (400, 500, 600)]


def make_user(email, user_type):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name="Polish",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


@pytest.fixture
def provider():
    return make_user("polish@example.com", UserType.SERVICE_PROVIDER)


@pytest.fixture
def provider_client(client, provider):
    client.force_login(provider)
    return client


@pytest.fixture
def draft(provider):
    survey = Survey.objects.create(provider=provider, title='Bus "night" & day', description="D")
    Question.objects.create(
        survey=survey,
        question_text="Any comments?",
        question_type=QuestionType.OPEN_TEXT,
        is_required=True,
        order_index=0,
    )
    return survey


def get_html(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return response.content.decode()


def dialog_markup(html):
    match = re.search(r'<div class="modal fade" id="confirmDialog".*?(?=<script)', html, re.S)
    assert match, "confirm dialog missing"
    return match.group(0)


# Fonts


def test_fonts_css_names_the_three_arabic_files_and_each_exists():
    fonts_css = Path(finders.find("vendor/fonts/fonts.css"))
    text = fonts_css.read_text(encoding="utf-8")

    for name in ARABIC_FILES:
        assert f"url({name})" in text
        assert (fonts_css.parent / name).is_file(), name
    assert text.count("font-family: 'IBM Plex Sans Arabic';") == 3


def test_body_font_lists_ibm_plex_sans_arabic_second():
    tokens = Path(finders.find("css/tokens.css")).read_text(encoding="utf-8")
    value = re.search(r"--ss-font-body:\s*([^;]+);", tokens).group(1)

    families = [family.strip() for family in value.split(",")]
    assert families[:2] == ["'IBM Plex Sans'", "'IBM Plex Sans Arabic'"]


# Back links


@pytest.mark.django_db
def test_analytics_page_and_response_list_have_no_back_links(provider_client, provider):
    survey = make_survey(provider, title="Polish analytics")
    add_responses(survey, 5)

    for name in ("analysis:analytics_dashboard", "analysis:response_list"):
        html = get_html(provider_client, reverse(name, args=[survey.survey_id]))
        assert 'class="analytics-tabs"' in html
        assert "Back to analytics" not in html
        assert "Back to surveys" not in html


@pytest.mark.django_db
def test_questions_share_and_templates_pages_have_no_back_to_surveys(provider_client, provider, draft):
    published = make_survey(provider, title="Polish share")
    urls = [
        reverse("surveys:manage_questions", args=[draft.survey_id]),
        reverse("surveys:share_survey", args=[published.survey_id]),
        reverse("surveys:survey_templates"),
    ]

    for url in urls:
        assert "Back to surveys" not in get_html(provider_client, url), url


@pytest.mark.django_db
def test_submit_page_keeps_back_to_surveys(provider_client, draft):
    TargetingCriteria.objects.create(survey=draft, age_min=18, age_max=60)
    html = get_html(provider_client, reverse("surveys:submit_for_review", args=[draft.survey_id]))

    assert "Back to surveys" in html


# Confirm dialog


@pytest.mark.django_db
def test_provider_page_has_the_confirm_dialog_without_a_form(provider_client):
    html = get_html(provider_client, reverse("surveys:survey_list"))
    dialog = dialog_markup(html)

    assert html.count('id="confirmDialog"') == 1
    assert re.search(r'id="confirmDialog"[^>]*data-csrf="[^"]+"', dialog)
    assert "<form" not in dialog
    assert 'class="btn btn-primary"' not in dialog
    assert 'data-bs-dismiss="modal">Cancel</button>' in dialog
    assert "data-confirm-go" in dialog


@pytest.mark.django_db
def test_respondent_and_visitor_pages_have_no_confirm_dialog(client):
    assert "confirmDialog" not in get_html(client, reverse("users:login"))

    client.force_login(make_user("polish-respondent@example.com", UserType.RESPONDENT))
    assert "confirmDialog" not in get_html(client, reverse("home"))


@pytest.mark.django_db
def test_admin_overview_has_no_confirm_dialog(client):
    client.force_login(make_user("polish-admin@example.com", UserType.ADMIN))

    assert "confirmDialog" not in get_html(client, reverse("admin_panel:admin_dashboard"))


@pytest.mark.django_db
def test_delete_question_form_uses_the_dialog(provider_client, draft):
    html = get_html(provider_client, reverse("surveys:manage_questions", args=[draft.survey_id]))
    question = draft.questions.get()
    action = reverse("surveys:delete_question", args=[draft.survey_id, question.question_id])
    form = re.search(rf'<form[^>]*action="{re.escape(action)}"[^>]*>', html, re.S).group(0)

    assert 'data-confirm-title="Delete question?"' in form
    assert 'data-confirm-body="This deletes the question and its options. It cannot be undone."' in form
    assert 'data-confirm-action="Delete question"' in form
    assert "onsubmit" not in form


@pytest.mark.django_db
def test_list_delete_item_keeps_its_href_and_opens_the_dialog(provider_client, draft):
    html = get_html(provider_client, reverse("surveys:survey_list"))
    href = reverse("surveys:delete_survey", args=[draft.survey_id])
    item = re.search(rf'<a[^>]*href="{re.escape(href)}"[^>]*>', html).group(0)

    assert 'data-confirm-title="Delete survey?"' in item
    assert 'data-confirm-action="Delete survey"' in item
    assert "&ldquo;Bus &quot;night&quot; &amp; day&rdquo;" in item
