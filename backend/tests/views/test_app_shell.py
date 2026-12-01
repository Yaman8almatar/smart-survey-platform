"""TASK-76: providers and admins get the role sidebar; visitors and respondents keep the navbar."""

import re

import pytest
from django.test import RequestFactory
from django.urls import resolve, reverse

from apps.core.models import Question, Survey, TargetingCriteria, User
from config.context_processors import nav_section
from core.enums import USER_TYPE_LABELS, AccountStatus, QuestionType, SurveyStatus, UserType
from services.survey_service import SurveyService
from tests.review_helpers import create_admin

pytestmark = pytest.mark.django_db


def make_user(email, user_type, name="Shell User"):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name=name,
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


def make_survey(provider, status=SurveyStatus.DRAFT):
    survey = Survey.objects.create(provider=provider, title="Shell survey", status=status)
    TargetingCriteria.objects.create(survey=survey)
    Question.objects.create(
        survey=survey,
        question_text="How was it?",
        question_type=QuestionType.OPEN_TEXT,
        is_required=True,
        order_index=0,
    )
    return survey


@pytest.fixture
def provider():
    return make_user("shell-provider@example.com", UserType.SERVICE_PROVIDER, "Lina Provider")


@pytest.fixture
def provider_client(client, provider):
    client.force_login(provider)
    return client


@pytest.fixture
def admin_client(client):
    client.force_login(create_admin("shell-admin@example.com"))
    return client


def html_of(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return response.content.decode()


def nav_link(html, url):
    """Return the opening tag of the sidebar link to url."""
    return re.search(rf'<a class="app-nav-link" href="{re.escape(url)}"[^>]*>', html).group(0)


# --- Which shell ----------------------------------------------------------------------------


def test_a_provider_page_renders_the_sidebar_and_no_navbar(provider_client):
    html = html_of(provider_client, reverse("surveys:survey_list"))

    assert 'id="appSidebar"' in html
    assert 'class="app-sidebar offcanvas-lg offcanvas-start"' in html
    assert "app-navbar" not in html
    assert "app-footer" not in html


def test_an_admin_page_renders_the_sidebar_and_no_navbar(admin_client):
    html = html_of(admin_client, reverse("admin_panel:user_management"))

    assert 'id="appSidebar"' in html
    assert "app-navbar" not in html


def test_a_respondent_page_renders_the_navbar_and_no_sidebar(client):
    client.force_login(make_user("shell-respondent@example.com", UserType.RESPONDENT))

    html = html_of(client, reverse("responses:use_app"))

    assert "app-navbar" in html
    assert "app-footer" in html
    assert "appSidebar" not in html


def test_the_login_page_renders_the_navbar_and_no_sidebar(client):
    html = html_of(client, reverse("users:login"))

    assert "app-navbar" in html
    assert "appSidebar" not in html


# --- Sidebar content ------------------------------------------------------------------------


def test_the_provider_sidebar_lists_its_three_items_and_the_user(provider_client):
    html = html_of(provider_client, reverse("surveys:survey_templates"))

    for url in (
        reverse("surveys:provider_dashboard"),
        reverse("surveys:survey_list"),
        reverse("surveys:survey_templates"),
    ):
        assert nav_link(html, url)
    for icon in ("bi-house-door", "bi-ui-checks", "bi-files"):
        assert f'class="bi {icon}"' in html
    assert html.count('class="app-nav-link"') == 3
    assert "Create survey" not in html
    assert "Lina Provider" in html
    assert USER_TYPE_LABELS[UserType.SERVICE_PROVIDER] in html


def test_the_admin_sidebar_lists_its_four_items(admin_client):
    html = html_of(admin_client, reverse("admin_panel:admin_dashboard"))

    for url in (
        reverse("admin_panel:admin_dashboard"),
        reverse("admin_panel:review_queue"),
        reverse("admin_panel:user_management"),
        reverse("admin_panel:system_reports"),
    ):
        assert nav_link(html, url)
    assert html.count('class="app-nav-link"') == 4
    assert f'<span class="app-sidebar__role">{USER_TYPE_LABELS[UserType.ADMIN]}</span>' in html


def test_the_brand_links_to_the_role_overview(provider_client):
    html = html_of(provider_client, reverse("surveys:survey_list"))

    assert re.search(
        rf'<a class="app-sidebar__brand" href="{reverse("surveys:provider_dashboard")}">'
        r".*?<span>Smart Survey</span>",
        html,
        re.S,
    )


def test_the_current_item_carries_aria_current(provider_client):
    html = html_of(provider_client, reverse("surveys:survey_templates"))

    assert 'aria-current="page"' in nav_link(html, reverse("surveys:survey_templates"))
    assert 'aria-current="page"' not in nav_link(html, reverse("surveys:survey_list"))
    assert html.count('aria-current="page"') == 1


def test_sign_out_posts_to_logout(provider_client):
    html = html_of(provider_client, reverse("surveys:survey_list"))

    form = re.search(
        rf'<form method="post" action="{reverse("users:logout")}"[^>]*>.*?</form>', html, re.S
    ).group(0)
    assert "csrfmiddlewaretoken" in form
    assert re.search(r'<button[^>]*type="submit"[^>]*>.*?Sign out\s*</button>', form, re.S)


def test_the_menu_button_and_the_close_button_control_the_panel(provider_client):
    html = html_of(provider_client, reverse("surveys:survey_list"))

    menu = re.search(r'<button[^>]*aria-label="Open menu"[^>]*>', html).group(0)
    assert 'data-bs-toggle="offcanvas"' in menu
    assert 'data-bs-target="#appSidebar"' in menu
    assert 'aria-controls="appSidebar"' in menu
    close = re.search(r'<button[^>]*aria-label="Close menu"[^>]*>', html).group(0)
    assert 'data-bs-dismiss="offcanvas"' in close
    assert 'data-bs-target="#appSidebar"' in close


# --- nav_section ----------------------------------------------------------------------------


def section_of(client, url):
    return client.get(url).context["nav_section"]


def test_nav_section_of_provider_pages(provider_client, provider):
    draft = make_survey(provider)
    published = make_survey(provider, SurveyStatus.PUBLISHED)

    assert section_of(provider_client, reverse("surveys:provider_dashboard")) == "overview"
    assert section_of(provider_client, reverse("surveys:survey_list")) == "surveys"
    assert (
        section_of(provider_client, reverse("surveys:manage_questions", args=[draft.pk]))
        == "surveys"
    )
    assert (
        section_of(
            provider_client, reverse("analysis:analytics_dashboard", args=[published.pk])
        )
        == "surveys"
    )
    assert section_of(provider_client, reverse("surveys:survey_templates")) == "templates"


def test_nav_section_of_admin_pages(admin_client, provider):
    survey = make_survey(provider)
    SurveyService().submit_for_review(provider, survey.survey_id)

    assert section_of(admin_client, reverse("admin_panel:admin_dashboard")) == "overview"
    assert section_of(admin_client, reverse("admin_panel:review_queue")) == "review"
    assert (
        section_of(admin_client, reverse("admin_panel:review_survey", args=[survey.pk]))
        == "review"
    )
    assert section_of(admin_client, reverse("admin_panel:user_management")) == "users"
    assert section_of(admin_client, reverse("admin_panel:system_reports")) == "reports"


def test_nav_section_is_empty_elsewhere_and_without_a_match():
    request = RequestFactory().get("/")
    request.resolver_match = resolve(reverse("users:login"))
    assert nav_section(request) == {"nav_section": ""}

    request.resolver_match = None
    assert nav_section(request) == {"nav_section": ""}
