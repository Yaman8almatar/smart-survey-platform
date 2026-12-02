"""TASK-80: fixes from the website check after TASK-79.

Fresh static files under runserver, the response table kept inside its scroll box,
and one message plus the home page for a signed-in user of the wrong role.
"""

import re

import pytest
from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.management import get_commands
from django.urls import reverse

from core.enums import UserType
from tests.views.test_response_pages_view import make_survey, make_user

PROVIDER_ONLY = "Only service providers can manage surveys."
# The export is refused by QualityService, which words its own message.
ANALYTICS_ONLY = "Only service providers can view survey analytics."
ACCESS_DENIED = "Access denied."


def provider_pages(survey):
    survey_id = survey.survey_id
    return [
        (reverse("analysis:analytics_dashboard", args=[survey_id]), PROVIDER_ONLY),
        (reverse("analysis:response_list", args=[survey_id]), PROVIDER_ONLY),
        (reverse("analysis:response_export_csv", args=[survey_id]), ANALYTICS_ONLY),
    ]


def test_runserver_comes_from_whitenoise():
    assert get_commands()["runserver"] == "whitenoise.runserver_nostatic"


def test_whitenoise_runserver_sits_directly_above_staticfiles():
    apps = list(settings.INSTALLED_APPS)
    index = apps.index("whitenoise.runserver_nostatic")
    assert apps[index + 1] == "django.contrib.staticfiles"


def test_table_responsive_is_positioned():
    path = finders.find("css/site.css")
    assert path
    with open(path, encoding="utf-8") as handle:
        css = handle.read()
    rules = re.findall(r"\.table-responsive\s*\{([^}]*)\}", css)
    assert any(re.search(r"position:\s*relative\s*;", body) for body in rules)


@pytest.mark.django_db
@pytest.mark.parametrize("user_type", [UserType.RESPONDENT, UserType.ADMIN])
def test_a_wrong_role_goes_home_with_one_message(client, user_type):
    survey = make_survey(make_user(UserType.SERVICE_PROVIDER))
    client.force_login(make_user(user_type))

    for url, message in provider_pages(survey):
        response = client.get(url)
        assert response.status_code == 302, url
        assert response.url == reverse("home"), url

        page = client.get(response.url)
        assert page.status_code == 200, url
        content = page.content.decode()
        assert content.count(message) == 1, url
        assert content.count("Only service providers can") == 1, url


@pytest.mark.django_db
def test_a_respondent_on_the_survey_list_goes_home(client):
    client.force_login(make_user(UserType.RESPONDENT))

    response = client.get(reverse("surveys:survey_list"))

    assert response.status_code == 302
    assert response.url == reverse("home")


@pytest.mark.django_db
def test_a_provider_on_an_admin_page_goes_home_with_one_message(client):
    client.force_login(make_user(UserType.SERVICE_PROVIDER))

    response = client.get(reverse("admin_panel:admin_dashboard"))

    assert response.status_code == 302
    assert response.url == reverse("home")
    page = client.get(response.url)
    assert page.content.decode().count(ACCESS_DENIED) == 1


@pytest.mark.django_db
def test_an_anonymous_visitor_still_goes_to_sign_in(client):
    survey = make_survey(make_user(UserType.SERVICE_PROVIDER))

    response = client.get(reverse("analysis:analytics_dashboard", args=[survey.survey_id]))

    assert response.status_code == 302
    assert response.url == reverse("users:login")


@pytest.mark.django_db
def test_another_provider_still_goes_to_the_provider_overview(client):
    survey = make_survey(make_user(UserType.SERVICE_PROVIDER))
    client.force_login(make_user(UserType.SERVICE_PROVIDER))

    for url, _message in provider_pages(survey):
        response = client.get(url)
        assert response.status_code == 302, url
        assert response.url == reverse("surveys:provider_dashboard"), url
