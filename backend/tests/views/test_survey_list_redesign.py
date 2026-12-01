"""TASK-76: the provider survey list as rows with a ring, one actions menu, tabs and a search."""

import re

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.core.models import Response, Survey, User
from core.enums import AccountStatus, SurveyStatus, UserType

pytestmark = pytest.mark.django_db

LIST_URL = reverse("surveys:survey_list")


def make_user(email, user_type=UserType.SERVICE_PROVIDER):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name="User",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


@pytest.fixture
def provider():
    return make_user("redesign-provider@example.com")


@pytest.fixture
def provider_client(client, provider):
    client.force_login(provider)
    return client


@pytest.fixture
def make_survey(provider):
    def _make(title, status=SurveyStatus.DRAFT, **fields):
        return Survey.objects.create(provider=provider, title=title, status=status, **fields)

    return _make


def add_responses(survey, n):
    for number in range(n):
        respondent = make_user(f"ring-{survey.pk}-{number}@example.com", UserType.RESPONDENT)
        Response.objects.create(survey=survey, respondent=respondent)


def page(client, params=None):
    response = client.get(LIST_URL, params or {})
    assert response.status_code == 200
    return response.content.decode()


def rows(html):
    """Return {title: row html} of every survey row."""
    found = {}
    for row in re.findall(r'<li class="survey-row">.*?</li>\s*<!-- /survey-row -->', html, re.S):
        title = re.search(r'class="survey-row__title"[^>]*>(.*?)</a>', row, re.S).group(1)
        found[title.strip()] = row
    return found


def tab(html, label):
    return re.search(
        rf'<a class="survey-tab" href="([^"]*)"([^>]*)><span>{label}</span> '
        r'<span class="survey-tab__count">(\d+)</span></a>',
        html,
    )


@pytest.fixture
def mixed(make_survey):
    return {
        "draft": make_survey("Draft one"),
        "draft2": make_survey("Draft two"),
        "published": make_survey("Campus BUS service", SurveyStatus.PUBLISHED),
        "paused": make_survey("Food court", SurveyStatus.PAUSED),
        "pending": make_survey("Pending one", SurveyStatus.PENDING_REVIEW),
    }


# --- Header, tabs and search ----------------------------------------------------------------


def test_the_header_counts_surveys_and_has_one_primary_action(provider_client, mixed):
    html = page(provider_client)

    assert re.search(r"<h1>Surveys</h1>", html)
    assert "5 surveys. 1 collecting answers now." in html
    assert html.count('class="btn btn-primary"') == 1
    assert f'<a class="btn btn-primary" href="{reverse("surveys:create_survey")}">' in html
    assert "New survey" in html
    assert "page-kicker" not in html


def test_the_header_says_one_survey_in_the_singular(provider_client, make_survey):
    make_survey("Only one", SurveyStatus.PUBLISHED)

    assert "1 survey. 1 collecting answers now." in page(provider_client)


def test_the_tabs_show_each_status_with_its_count(provider_client, mixed):
    html = page(provider_client)

    expected = {
        "All": ("?", 5),
        "Draft": ("?status=DRAFT", 2),
        "Pending review": ("?status=PENDING_REVIEW", 1),
        "Published": ("?status=PUBLISHED", 1),
        "Paused": ("?status=PAUSED", 1),
        "Closed": ("?status=CLOSED", 0),
    }
    for label, (href, count) in expected.items():
        match = tab(html, label)
        assert match, label
        assert match.group(1) == href
        assert int(match.group(3)) == count
    assert 'aria-current="page"' in tab(html, "All").group(2)
    assert 'aria-current="page"' not in tab(html, "Draft").group(2)


def test_a_status_tab_shows_only_its_surveys(provider_client, mixed):
    html = page(provider_client, {"status": "PAUSED"})

    assert list(rows(html)) == ["Food court"]
    assert 'aria-current="page"' in tab(html, "Paused").group(2)
    assert 'name="status" value="PAUSED"' in html


def test_an_unknown_status_shows_every_survey(provider_client, mixed):
    html = page(provider_client, {"status": "BAD"})

    assert len(rows(html)) == 5
    assert 'aria-current="page"' in tab(html, "All").group(2)


def test_the_search_matches_the_title_in_any_letter_case(provider_client, mixed):
    html = page(provider_client, {"q": "  bus "})

    assert list(rows(html)) == ["Campus BUS service"]
    assert 'value="bus"' in html
    assert tab(html, "Draft").group(1) == "?status=DRAFT&amp;q=bus"


def test_the_search_form(provider_client, mixed):
    html = page(provider_client)

    assert '<label class="visually-hidden" for="survey-search">Search surveys</label>' in html
    assert '<input type="search" name="q" placeholder="Search by title"' in html
    assert re.search(r"<button[^>]*>\s*Search\s*</button>", html)


# --- Empty states ---------------------------------------------------------------------------


def test_no_survey_at_all(provider_client):
    html = page(provider_client)

    assert "No surveys yet." in html
    assert f'<a href="{reverse("surveys:create_survey")}">Create your first survey.</a>' in html
    assert "No survey matches your search." not in html


def test_a_filter_without_a_match(provider_client, mixed):
    html = page(provider_client, {"q": "nothing like this"})

    assert "No survey matches your search." in html
    assert f'<a href="{LIST_URL}">Clear</a>' in html
    assert "No surveys yet." not in html


# --- Rows -----------------------------------------------------------------------------------


def test_the_title_links_by_status(provider_client, mixed):
    found = rows(page(provider_client))

    def title_href(title):
        return re.search(r'<a class="survey-row__title" href="([^"]*)" dir="auto">', found[title]).group(1)

    assert title_href("Campus BUS service") == reverse(
        "analysis:analytics_dashboard", args=[mixed["published"].pk]
    )
    assert title_href("Food court") == reverse(
        "analysis:analytics_dashboard", args=[mixed["paused"].pk]
    )
    assert title_href("Pending one") == reverse(
        "surveys:preview_survey", args=[mixed["pending"].pk]
    )
    assert title_href("Draft one") == reverse(
        "surveys:manage_questions", args=[mixed["draft"].pk]
    )


def test_a_reached_target_shows_the_full_ring_in_the_accent(provider_client, make_survey):
    survey = make_survey("Reached", SurveyStatus.CLOSED, target_responses=10)
    add_responses(survey, 10)

    row = rows(page(provider_client))["Reached"]

    assert 'role="img" aria-label="10 of 10 responses"' in row
    assert "response-ring--reached" in row
    assert ">100%</text>" in row
    assert 'stroke-dasharray="125.66 125.66"' in row
    assert re.search(r">\s*10 of 10 responses\s*<", row)


def test_a_ring_below_the_target_shows_the_percent(provider_client, make_survey):
    survey = make_survey("Halfway", SurveyStatus.PUBLISHED, target_responses=8)
    add_responses(survey, 3)

    row = rows(page(provider_client))["Halfway"]

    assert 'aria-label="3 of 8 responses"' in row
    assert ">38%</text>" in row
    assert 'stroke-dasharray="47.12 125.66"' in row
    assert "response-ring--reached" not in row


def test_a_ring_without_a_target_shows_the_count(provider_client, make_survey):
    survey = make_survey("Open ended", SurveyStatus.PUBLISHED)
    add_responses(survey, 1)

    row = rows(page(provider_client))["Open ended"]

    assert 'aria-label="1 response"' in row
    assert ">1</text>" in row
    assert 'stroke-dasharray="0.00 125.66"' in row


def test_drafts_and_pending_surveys_show_an_icon_instead_of_a_ring(provider_client, mixed):
    found = rows(page(provider_client))

    assert 'class="bi bi-pencil"' in found["Draft one"]
    assert 'class="bi bi-hourglass-split"' in found["Pending one"]
    assert "response-ring" not in found["Draft one"]
    assert "Waiting for review" in found["Pending one"]


def test_each_row_shows_its_created_date(provider_client, mixed):
    day = timezone.localtime(mixed["draft"].created_at)

    row = rows(page(provider_client))["Draft one"]

    assert f"Created {day.day} {day:%b %Y}" in row


# --- Actions menu ---------------------------------------------------------------------------


def menu_items(row):
    return re.findall(r'class="dropdown-item[^"]*"[^>]*>\s*<i[^>]*></i>\s*([^<]+?)\s*<', row)


def test_a_draft_menu_holds_edit_and_delete(provider_client, mixed):
    row = rows(page(provider_client))["Draft one"]

    assert menu_items(row) == [
        "Edit",
        "Manage questions",
        "Targeting criteria",
        "Submit for review",
        "Copy",
        "Delete",
    ]
    assert f'href="{reverse("surveys:edit_survey", args=[mixed["draft"].pk])}"' in row
    assert f'href="{reverse("surveys:delete_survey", args=[mixed["draft"].pk])}"' in row
    assert '<hr class="dropdown-divider">' in row


def test_a_published_menu_holds_pause_and_close(provider_client, mixed):
    row = rows(page(provider_client))["Campus BUS service"]

    assert menu_items(row) == ["Analytics", "Share", "Pause", "Close", "Copy"]
    survey_id = mixed["published"].pk
    for action in ("pause_survey", "close_survey", "copy_survey"):
        assert f'action="{reverse(f"surveys:{action}", args=[survey_id])}"' in row
    assert row.count('<button class="dropdown-item" type="submit">') == 3
    assert "csrfmiddlewaretoken" in row


def test_a_pending_menu_holds_only_copy(provider_client, mixed):
    row = rows(page(provider_client))["Pending one"]

    assert menu_items(row) == ["Copy"]
    assert "dropdown-divider" not in row


def test_the_menu_toggle_names_its_survey(provider_client, mixed):
    row = rows(page(provider_client))["Food court"]

    toggle = re.search(r"<button[^>]*data-bs-toggle=\"dropdown\"[^>]*>", row).group(0)
    assert 'aria-label="Actions for Food court"' in toggle
    assert 'aria-expanded="false"' in toggle
    assert 'class="bi bi-three-dots"' in row
    assert "dropdown-menu dropdown-menu-end" in row
