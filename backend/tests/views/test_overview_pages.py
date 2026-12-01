"""TASK-76: the provider and admin overview pages: linked figures and what needs attention."""

import datetime
import re

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.core.models import Question, Survey, TargetingCriteria, User
from core.enums import AccountStatus, QuestionType, SurveyStatus, UserType
from services.survey_review_service import SurveyReviewService
from services.survey_service import SurveyService
from tests.review_helpers import create_admin

pytestmark = pytest.mark.django_db

LIST_URL = reverse("surveys:survey_list")
USERS_URL = reverse("admin_panel:user_management")
QUEUE_URL = reverse("admin_panel:review_queue")


def days(n):
    return timezone.localdate() + datetime.timedelta(days=n)


def make_user(email, user_type, name="User", status=AccountStatus.ACTIVE):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name=name,
        user_type=user_type,
        account_status=status,
    )


def make_survey(provider, title, status=SurveyStatus.DRAFT, **fields):
    survey = Survey.objects.create(provider=provider, title=title, status=status, **fields)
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
    return make_user("overview-provider@example.com", UserType.SERVICE_PROVIDER, "Lina Provider")


@pytest.fixture
def provider_client(client, provider):
    client.force_login(provider)
    return client


@pytest.fixture
def admin_client(client):
    client.force_login(create_admin("overview-admin@example.com"))
    return client


def html_of(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return response.content.decode()


def section(html, heading):
    """Return the html of the <section> whose h2 is heading."""
    return re.search(
        rf'<section[^>]*>\s*<h2[^>]*>{heading}</h2>.*?</section>', html, re.S
    ).group(0)


def figure_href(html, label):
    return re.search(
        rf'<a class="metric-card metric-link" href="([^"]*)">\s*<span>{label}</span>', html
    ).group(1)


# --- Provider overview ----------------------------------------------------------------------


def test_the_provider_overview_header(provider_client):
    html = html_of(provider_client, reverse("surveys:provider_dashboard"))

    assert "<h1>Overview</h1>" in html
    assert "Your surveys at a glance." in html
    assert html.count('class="btn btn-primary"') == 1
    assert "My surveys" not in html
    assert "page-kicker" not in html


def test_each_provider_figure_links_to_its_filtered_list(provider_client):
    html = html_of(provider_client, reverse("surveys:provider_dashboard"))

    assert figure_href(html, "Total surveys") == LIST_URL
    assert figure_href(html, "Draft") == f"{LIST_URL}?status=DRAFT"
    assert figure_href(html, "Pending review") == f"{LIST_URL}?status=PENDING_REVIEW"
    assert figure_href(html, "Published") == f"{LIST_URL}?status=PUBLISHED"
    assert figure_href(html, "Paused") == f"{LIST_URL}?status=PAUSED"
    assert figure_href(html, "Closed") == f"{LIST_URL}?status=CLOSED"
    assert html.count('class="col-sm-6 col-lg-4"') == 6


def test_a_returned_draft_and_a_survey_closing_tomorrow_need_attention(provider_client, provider):
    returned = make_survey(provider, "Returned draft")
    SurveyService().submit_for_review(provider, returned.survey_id)
    SurveyReviewService().reject(create_admin(), returned.survey_id, "Question 1 is leading.")
    closing = make_survey(provider, "Closing soon", SurveyStatus.PUBLISHED, closes_on=days(1))
    make_survey(provider, "Closing later", SurveyStatus.PUBLISHED, closes_on=days(3))

    html = html_of(provider_client, reverse("surveys:provider_dashboard"))
    attention = section(html, "Needs attention")

    assert "Changes requested: Question 1 is leading." in attention
    assert f'href="{reverse("surveys:manage_questions", args=[returned.pk])}"' in attention
    day = days(1)
    assert f"Closes on {day.day} {day:%b %Y}" in attention
    assert f'href="{reverse("analysis:analytics_dashboard", args=[closing.pk])}"' in attention
    assert attention.index("Returned draft") < attention.index("Closing soon")
    assert "Closing later" not in attention
    assert "Nothing needs your attention." not in html


def test_a_survey_closing_today_needs_attention(provider_client, provider):
    make_survey(provider, "Closing today", SurveyStatus.PUBLISHED, closes_on=days(0))

    attention = section(
        html_of(provider_client, reverse("surveys:provider_dashboard")), "Needs attention"
    )

    assert "Closing today" in attention


def test_nothing_needs_attention(provider_client, provider):
    make_survey(provider, "Plain draft")
    make_survey(provider, "Paused soon", SurveyStatus.PAUSED, closes_on=days(1))

    html = html_of(provider_client, reverse("surveys:provider_dashboard"))

    assert "Nothing needs your attention." in section(html, "Needs attention")


def test_recent_surveys_are_compact_rows_with_a_link_to_the_list(provider_client, provider):
    for number in range(6):
        make_survey(provider, f"Survey {number}")
    published = make_survey(provider, "Published one", SurveyStatus.PUBLISHED)

    recent = section(
        html_of(provider_client, reverse("surveys:provider_dashboard")), "Recent surveys"
    )

    assert recent.count('class="survey-row__title"') == 5
    assert f'href="{reverse("analysis:analytics_dashboard", args=[published.pk])}"' in recent
    assert "Survey 0" not in recent
    assert "dropdown" not in recent
    assert "btn" not in recent
    assert f'<a href="{LIST_URL}">See all surveys</a>' in recent


# --- Admin overview -------------------------------------------------------------------------


def test_the_admin_overview_header_and_figures(admin_client, provider):
    make_user("r1@example.com", UserType.RESPONDENT)
    make_user("r2@example.com", UserType.RESPONDENT, status=AccountStatus.SUSPENDED)
    SurveyService().submit_for_review(provider, make_survey(provider, "Waiting").survey_id)

    html = html_of(admin_client, reverse("admin_panel:admin_dashboard"))

    assert "<h1>Overview</h1>" in html
    assert "Platform activity at a glance." in html
    assert "page-kicker" not in html
    assert 'class="btn' not in html
    assert figure_href(html, "Waiting for review") == QUEUE_URL
    assert figure_href(html, "Service providers") == f"{USERS_URL}?type=SERVICE_PROVIDER"
    assert figure_href(html, "Respondents") == f"{USERS_URL}?type=RESPONDENT"
    assert figure_href(html, "Suspended accounts") == f"{USERS_URL}?status=SUSPENDED"
    for label, count in (
        ("Waiting for review", 1),
        ("Service providers", 1),
        ("Respondents", 2),
        ("Suspended accounts", 1),
    ):
        assert re.search(rf"<span>{label}</span>\s*<strong>{count}</strong>", html), label


def test_the_admin_overview_lists_the_five_oldest_pending_surveys(admin_client, provider):
    now = timezone.now()
    for number in range(6):
        survey = make_survey(provider, f"Pending {number}")
        SurveyService().submit_for_review(provider, survey.survey_id)
        Survey.objects.filter(pk=survey.pk).update(
            submitted_at=now - datetime.timedelta(days=10 - number)
        )
    oldest = Survey.objects.get(title="Pending 0")

    waiting = section(
        html_of(admin_client, reverse("admin_panel:admin_dashboard")), "Waiting for review"
    )

    titles = re.findall(r'class="overview-row__title"[^>]*>(.*?)</a>', waiting)
    assert titles == [f"Pending {number}" for number in range(5)]
    assert f'href="{reverse("admin_panel:review_survey", args=[oldest.pk])}"' in waiting
    assert "Lina Provider" in waiting
    sent = timezone.localtime(oldest.submitted_at)
    assert f"Sent {sent.day} {sent:%b %Y}" in waiting
    assert f'<a href="{QUEUE_URL}">Open the review queue</a>' in waiting


def test_no_survey_is_waiting_for_review(admin_client):
    html = html_of(admin_client, reverse("admin_panel:admin_dashboard"))

    assert "No survey is waiting for review." in section(html, "Waiting for review")
