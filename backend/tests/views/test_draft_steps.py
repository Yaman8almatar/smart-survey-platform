"""TASK-78: the Details, Questions, Targeting, Submit bar on a draft's pages, and save and continue."""

import re

import pytest
from django.urls import reverse

from apps.core.models import Question, Survey, TargetingCriteria, User
from core.enums import AccountStatus, Gender, QuestionType, SurveyStatus, UserType

pytestmark = pytest.mark.django_db

HINT = "To submit, add at least one question and save the targeting."


@pytest.fixture
def provider():
    return User.objects.create_user(
        email="steps@example.com",
        password="strong-password",
        name="Steps",
        user_type=UserType.SERVICE_PROVIDER,
        account_status=AccountStatus.ACTIVE,
    )


@pytest.fixture
def provider_client(client, provider):
    client.force_login(provider)
    return client


def make_survey(provider, status=SurveyStatus.DRAFT, question=False, targeting=False):
    survey = Survey.objects.create(provider=provider, title="Steps", status=status)
    if question:
        Question.objects.create(
            survey=survey,
            question_text="How was it?",
            question_type=QuestionType.OPEN_TEXT,
            order_index=0,
        )
    if targeting:
        TargetingCriteria.objects.create(survey=survey)
    return survey


def page(name, survey):
    return reverse(f"surveys:{name}", args=[survey.survey_id])


def html_of(provider_client, url):
    response = provider_client.get(url)
    assert response.status_code == 200
    return response.content.decode()


def bar(html):
    return re.search(r'<nav class="draft-steps".*?</nav>', html, re.S).group(0)


def steps(html):
    """Return (state, inner html) of each step, in order."""
    return re.findall(r'<li class="draft-step draft-step--(\w+)">(.*?)</li>', bar(html), re.S)


def labels(html):
    return [re.search(r'draft-step__label">(\w+)', inner).group(1) for _, inner in steps(html)]


def test_edit_page_of_an_empty_draft_shows_four_steps_and_the_hint(provider_client, provider):
    survey = make_survey(provider)

    html = html_of(provider_client, page("edit_survey", survey))

    assert 'aria-label="Survey setup steps"' in html
    assert labels(html) == ["Details", "Questions", "Targeting", "Submit"]
    details, questions, targeting, submit = steps(html)
    assert details[0] == "current"
    assert 'aria-current="step"' in details[1]
    assert f'href="{page("manage_questions", survey)}"' in questions[1]
    assert f'href="{page("targeting_criteria", survey)}"' in targeting[1]
    assert submit[0] == "locked"
    assert 'aria-disabled="true"' in submit[1]
    assert page("submit_for_review", survey) not in html
    assert HINT in html


def test_questions_page_of_a_ready_draft_marks_done_and_links_submit(provider_client, provider):
    survey = make_survey(provider, question=True, targeting=True)

    html = html_of(provider_client, page("manage_questions", survey))

    details, questions, targeting, submit = steps(html)
    assert details[0] == "done" and "(done)" in details[1]
    assert targeting[0] == "done" and "(done)" in targeting[1]
    assert "bi-check2" in details[1]
    assert questions[0] == "current" and 'aria-current="step"' in questions[1]
    assert submit[0] == "todo"
    assert f'href="{page("submit_for_review", survey)}"' in submit[1]
    assert HINT not in html
    assert "Next: targeting" not in html


def test_submit_page_marks_submit_current(provider_client, provider):
    survey = make_survey(provider, question=True, targeting=True)

    html = html_of(provider_client, page("submit_for_review", survey))

    *_, submit = steps(html)
    assert submit[0] == "current"
    assert 'aria-current="step"' in submit[1]
    assert HINT not in html


def test_create_page_has_details_current_and_no_step_link(provider_client):
    html = html_of(provider_client, reverse("surveys:create_survey"))

    found = steps(html)
    assert [state for state, _ in found] == ["current", "todo", "todo", "todo"]
    assert "<a " not in bar(html)
    assert HINT not in html


def test_published_survey_has_no_step_bar(provider_client, provider):
    survey = make_survey(provider, status=SurveyStatus.PUBLISHED, question=True, targeting=True)

    html = html_of(provider_client, page("manage_questions", survey))

    assert "draft-steps" not in html


def test_edit_post_continues_to_the_questions_page(provider_client, provider):
    survey = make_survey(provider)

    response = provider_client.post(
        page("edit_survey", survey), {"title": "Renamed", "description": ""}
    )

    assert response.status_code == 302
    assert response.url == page("manage_questions", survey)


@pytest.mark.parametrize("question, target", [(True, "submit_for_review"), (False, "manage_questions")])
def test_targeting_post_continues_by_whether_a_question_exists(
    provider_client, provider, question, target
):
    survey = make_survey(provider, question=question)

    response = provider_client.post(page("targeting_criteria", survey), {"gender": Gender.ANY})

    assert response.status_code == 302
    assert response.url == page(target, survey)
    assert TargetingCriteria.objects.filter(survey=survey).exists()
