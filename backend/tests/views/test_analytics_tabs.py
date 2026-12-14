"""TASK-78: the analytics page in Overview, Quality, Sentiment and Questions tabs, with a
Responses tab that the response list shares.

Runs at the real threshold, services.disclosure.MIN_GROUP_SIZE (5 responses).
"""

import re

import pytest
from django.urls import reverse

from apps.core.models import User
from core.enums import AccountStatus, UserType
from tests.views.test_response_pages_view import add_response, add_responses, make_survey

pytestmark = pytest.mark.django_db

TABS = ["overview", "quality", "sentiment", "questions"]
MARKERS = [
    "<!-- Tab: Overview -->",
    "<!-- Tab: Quality -->",
    "<!-- Tab: Sentiment -->",
    "<!-- Tab: Questions -->",
]


@pytest.fixture
def provider():
    return User.objects.create_user(
        email="tabs@example.com",
        password="strong-password",
        name="Tabs",
        user_type=UserType.SERVICE_PROVIDER,
        account_status=AccountStatus.ACTIVE,
    )


@pytest.fixture
def survey(provider):
    return make_survey(provider, title="Tabs")


def analytics_url(survey):
    return reverse("analysis:analytics_dashboard", args=[survey.survey_id])


def list_url(survey):
    return reverse("analysis:response_list", args=[survey.survey_id])


def page(client, provider, url, **params):
    client.force_login(provider)
    response = client.get(url, params)
    assert response.status_code == 200
    return response.content.decode()


def nav(content):
    return re.search(r'<nav class="analytics-tabs".*?</nav>', content, re.S).group(0)


def tab_names(content):
    return re.findall(r'data-tab-name="(\w+)"', nav(content))


def tab(content, name):
    return re.search(rf'<button[^>]*data-tab-name="{name}"[^>]*>.*?</button>', nav(content), re.S).group(0)


def pane_open_tag(content, name):
    return re.search(rf'<div class="tab-pane[^"]*" id="tab-pane-{name}"[^>]*>', content).group(0)


def test_unlocked_page_has_four_tabs_then_responses_with_overview_open(client, provider, survey):
    add_responses(survey, 5)

    content = page(client, provider, analytics_url(survey))

    assert tab_names(content) == TABS
    assert 'role="tablist"' in nav(content)
    responses = f'<a class="analytics-tab" href="{list_url(survey)}">Responses</a>'
    assert responses in nav(content)
    assert nav(content).index("</ul>") < nav(content).index(responses)
    assert 'aria-selected="true"' in tab(content, "overview")
    for name in TABS[1:]:
        assert 'aria-selected="false"' in tab(content, name)
        assert "show active" not in pane_open_tag(content, name)
    assert "show active" in pane_open_tag(content, "overview")
    positions = [content.index(marker) for marker in MARKERS]
    assert positions == sorted(positions)
    assert 'role="tabpanel" aria-labelledby="tab-questions" tabindex="0"' in content
    assert "View responses" not in content


@pytest.mark.parametrize("params", [{"filter": ""}, {"group_by": "gender"}])
def test_filter_or_group_by_opens_the_questions_tab(client, provider, survey, params):
    add_responses(survey, 5)

    content = page(client, provider, analytics_url(survey), **params)

    assert 'aria-selected="true"' in tab(content, "questions")
    assert 'aria-selected="false"' in tab(content, "overview")
    assert "show active" in pane_open_tag(content, "questions")
    assert "show active" not in pane_open_tag(content, "overview")


def test_questions_tab_holds_one_form_with_both_selects(client, provider, survey):
    add_responses(survey, 5)

    content = page(client, provider, analytics_url(survey))

    questions = content.split("<!-- Tab: Questions -->", 1)[1]
    form = re.search(r'<form method="get"[^>]*class="results-filter">.*?</form>', questions, re.S).group(0)
    assert f'action="{analytics_url(survey)}"' in form
    assert re.findall(r'name="([^"]+)"', form) == ["group_by", "filter"]
    assert form.count("<button") == 1
    assert form.index("Group breakdown</h2>") < form.index("Filter results</h2>")


def test_locked_page_has_no_tabs(client, provider, survey):
    add_responses(survey, 4)

    content = page(client, provider, analytics_url(survey))

    assert "analytics-tabs" not in content
    assert "tab-pane" not in content


def test_quality_tab_counts_flagged_responses_still_included(client, provider, survey):
    add_responses(survey, 4)
    add_response(survey, minutes=9, attention_failed=2)

    quality = tab(page(client, provider, analytics_url(survey)), "quality")

    assert '<span class="analytics-tab__count">1</span>' in quality
    assert '<span class="visually-hidden"> flagged responses still included</span>' in quality


def test_quality_tab_has_no_count_without_a_flag(client, provider, survey):
    add_responses(survey, 5)

    quality = tab(page(client, provider, analytics_url(survey)), "quality")

    assert "analytics-tab__count" not in quality


def test_response_list_shows_the_tabs_with_responses_current(client, provider, survey):
    add_responses(survey, 5)

    content = page(client, provider, list_url(survey))

    tabs = nav(content)
    assert 'role="tablist"' not in tabs
    assert f'<a class="analytics-tab" href="{list_url(survey)}" aria-current="page">Responses</a>' in tabs
    links = re.findall(r'<a class="analytics-tab" href="([^"]+)"[^>]*>(\w+)</a>', tabs)
    assert links == [
        (f"{analytics_url(survey)}#overview", "Overview"),
        (f"{analytics_url(survey)}#quality", "Quality"),
        (f"{analytics_url(survey)}#sentiment", "Sentiment"),
        (f"{analytics_url(survey)}#questions", "Questions"),
        (list_url(survey), "Responses"),
    ]
    assert tabs.count('aria-current="page"') == 1
    assert "Back to analytics" not in content


def test_locked_response_list_has_no_tabs(client, provider, survey):
    add_responses(survey, 4)

    content = page(client, provider, list_url(survey))

    assert "analytics-tabs" not in content


def test_over_time_caption_is_in_syria_time(client, provider, survey):
    add_responses(survey, 5)

    content = page(client, provider, analytics_url(survey))

    assert "All submitted responses, by day (Syria time)." in content
    assert "UTC" not in content
