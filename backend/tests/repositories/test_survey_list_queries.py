"""TASK-76: the survey list filters, its status counts and the response counts of its rings."""

import datetime

import pytest
from django.utils import timezone

from apps.core.models import Response, Survey, User
from core.enums import AccountStatus, SurveyStatus, UserType
from core.exceptions import UnauthorizedAction
from repositories.response_repository import ResponseRepository
from repositories.survey_repository import SurveyRepository
from services.survey_service import SurveyService

pytestmark = pytest.mark.django_db


def make_user(email, user_type=UserType.SERVICE_PROVIDER):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name="User",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


def make_survey(provider, title, status=SurveyStatus.DRAFT, days_ago=0):
    survey = Survey.objects.create(provider=provider, title=title, status=status)
    created = timezone.now() - datetime.timedelta(days=days_ago)
    Survey.objects.filter(pk=survey.pk).update(created_at=created)
    return Survey.objects.get(pk=survey.pk)


def add_responses(survey, n):
    for _ in range(n):
        respondent = make_user(
            f"r{Response.objects.count()}-{survey.pk}@example.com", UserType.RESPONDENT
        )
        Response.objects.create(survey=survey, respondent=respondent)


@pytest.fixture
def provider():
    return make_user("list-provider@example.com")


@pytest.fixture
def surveys(provider):
    other = make_user("other-provider@example.com")
    return {
        "bus": make_survey(provider, "Campus BUS service", SurveyStatus.PUBLISHED, days_ago=3),
        "food": make_survey(provider, "Food court", SurveyStatus.PUBLISHED, days_ago=2),
        "library": make_survey(provider, "Library bus stop", SurveyStatus.DRAFT, days_ago=1),
        "paused": make_survey(provider, "Paused one", SurveyStatus.PAUSED, days_ago=0),
        "other": make_survey(other, "Other bus survey", SurveyStatus.PUBLISHED),
    }


def titles(rows):
    return [survey.title for survey in rows]


def test_find_by_provider_filters_by_status_newest_first(provider, surveys):
    rows = SurveyRepository().find_by_provider(provider.user_id, status=SurveyStatus.PUBLISHED)

    assert titles(rows) == ["Food court", "Campus BUS service"]


def test_find_by_provider_matches_the_title_in_another_letter_case(provider, surveys):
    rows = SurveyRepository().find_by_provider(provider.user_id, query="bus")

    assert titles(rows) == ["Library bus stop", "Campus BUS service"]


def test_find_by_provider_combines_status_and_title(provider, surveys):
    rows = SurveyRepository().find_by_provider(
        provider.user_id, status=SurveyStatus.DRAFT, query="BUS"
    )

    assert titles(rows) == ["Library bus stop"]


def test_find_by_provider_without_filters_returns_all_newest_first(provider, surveys):
    rows = SurveyRepository().find_by_provider(provider.user_id)

    assert titles(rows) == [
        "Paused one",
        "Library bus stop",
        "Food court",
        "Campus BUS service",
    ]
    assert "Other bus survey" not in titles(rows)


def test_count_by_survey_ids_counts_in_one_query(surveys, django_assert_num_queries):
    add_responses(surveys["bus"], 3)
    add_responses(surveys["food"], 1)
    add_responses(surveys["other"], 2)
    ids = [surveys["bus"].pk, surveys["food"].pk, surveys["library"].pk]

    with django_assert_num_queries(1):
        counts = ResponseRepository().count_by_survey_ids(ids)

    assert counts == {surveys["bus"].pk: 3, surveys["food"].pk: 1}


def test_count_by_survey_ids_counts_excluded_responses_too(surveys):
    add_responses(surveys["bus"], 2)
    Response.objects.filter(survey=surveys["bus"]).update(is_excluded=True)

    counts = ResponseRepository().count_by_survey_ids([surveys["bus"].pk])

    assert counts == {
        surveys["bus"].pk: ResponseRepository().count_submitted_for_survey(surveys["bus"].pk)
    }


def test_count_by_survey_ids_of_no_survey_is_empty():
    assert ResponseRepository().count_by_survey_ids([]) == {}


def test_count_by_status_for_provider(provider, surveys):
    counts = SurveyRepository().count_by_status_for_provider(provider.user_id)

    assert counts == {
        SurveyStatus.PUBLISHED: 2,
        SurveyStatus.DRAFT: 1,
        SurveyStatus.PAUSED: 1,
    }


def test_service_list_filters_and_adds_response_counts(provider, surveys):
    add_responses(surveys["bus"], 2)

    items = SurveyService().list_provider_survey_items(
        provider, status=SurveyStatus.PUBLISHED, query="bus"
    )

    assert [item["survey"].title for item in items] == ["Campus BUS service"]
    assert items[0]["response_count"] == 2
    assert items[0]["can_pause"] is True


def test_service_list_without_filters_returns_all_with_zero_counts(provider, surveys):
    items = SurveyService().list_provider_survey_items(provider)

    assert len(items) == 4
    assert {item["response_count"] for item in items} == {0}


def test_count_provider_surveys_by_status_has_every_status_and_all(provider, surveys):
    counts = SurveyService().count_provider_surveys_by_status(provider)

    assert counts == {
        SurveyStatus.DRAFT.value: 1,
        SurveyStatus.PENDING_REVIEW.value: 0,
        SurveyStatus.PUBLISHED.value: 2,
        SurveyStatus.PAUSED.value: 1,
        SurveyStatus.CLOSED.value: 0,
        "ALL": 4,
    }


def test_count_provider_surveys_by_status_refuses_a_respondent():
    respondent = make_user("list-respondent@example.com", UserType.RESPONDENT)

    with pytest.raises(UnauthorizedAction):
        SurveyService().count_provider_surveys_by_status(respondent)
