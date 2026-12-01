"""FR-19: the built-in templates and SurveyService.create_from_template."""

import pytest

from apps.core.models import Question, Survey, TargetingCriteria, User
from core.enums import AccountStatus, QuestionType, SurveyStatus, UserType
from core.exceptions import SurveyNotFound, UnauthorizedAction
from services.survey_service import SurveyService

pytestmark = pytest.mark.django_db

MC = QuestionType.MULTIPLE_CHOICE
RATING = QuestionType.RATING_SCALE
TEXT = QuestionType.OPEN_TEXT
MULTI = QuestionType.MULTI_SELECT

EXPECTED = {
    "course-feedback": (
        "Course evaluation",
        "Feedback on one course from its students.",
        [
            ("How many of the lectures did you attend?", MC, True,
             ["Almost all", "About half", "Few"]),
            ("The course content was clear.", RATING, True, []),
            ("The instructor explained the material well.", RATING, True, []),
            ("The workload was reasonable.", RATING, True, []),
            ("Would you recommend this course to other students?", MC, True,
             ["Yes", "No", "Not sure"]),
            ("What would improve this course?", TEXT, False, []),
        ],
    ),
    "service-satisfaction": (
        "Service satisfaction",
        "How satisfied customers are with a service.",
        [
            ("How satisfied are you with the service overall?", RATING, True, []),
            ("The service was fast.", RATING, True, []),
            ("The staff were helpful.", RATING, True, []),
            ("How did you hear about the service?", MC, True,
             ["Friends or family", "Social media", "Advertising", "Other"]),
            ("What should we change first?", TEXT, False, []),
        ],
    ),
    "event-feedback": (
        "Event feedback",
        "Feedback from people who attended an event.",
        [
            ("Which parts of the event did you attend?", MULTI, True,
             ["Opening talk", "Workshops", "Panel discussion", "Networking"]),
            ("The event was well organised.", RATING, True, []),
            ("The event was worth my time.", RATING, True, []),
            ("What did you like most, and what should change next time?", TEXT, False, []),
        ],
    ),
}


def _make_user(email, user_type=UserType.SERVICE_PROVIDER):
    return User.objects.create_user(
        email=email,
        password="strong-password",
        name="Test User",
        user_type=user_type,
        account_status=AccountStatus.ACTIVE,
    )


def test_three_templates_in_order_with_their_counts():
    assert SurveyService.list_templates() == [
        {
            "key": "course-feedback",
            "title": "Course evaluation",
            "description": "Feedback on one course from its students.",
            "question_count": 6,
        },
        {
            "key": "service-satisfaction",
            "title": "Service satisfaction",
            "description": "How satisfied customers are with a service.",
            "question_count": 5,
        },
        {
            "key": "event-feedback",
            "title": "Event feedback",
            "description": "Feedback from people who attended an event.",
            "question_count": 4,
        },
    ]


@pytest.mark.parametrize("key", list(EXPECTED))
def test_create_from_template_builds_the_exact_draft(key):
    provider = _make_user("provider@example.com")
    title, description, questions = EXPECTED[key]

    survey = SurveyService().create_from_template(provider, key)

    survey = Survey.objects.get(pk=survey.survey_id)
    assert survey.provider_id == provider.user_id
    assert survey.status == SurveyStatus.DRAFT
    assert (survey.title, survey.description) == (title, description)
    built = [
        (
            question.question_text,
            question.question_type,
            question.is_required,
            [option.option_text for option in question.options.order_by("order_index")],
        )
        for question in Question.objects.filter(survey=survey).order_by("order_index")
    ]
    assert built == questions
    assert list(
        Question.objects.filter(survey=survey).order_by("order_index").values_list(
            "order_index", flat=True
        )
    ) == list(range(len(questions)))
    assert not TargetingCriteria.objects.filter(survey=survey).exists()


def test_an_unknown_key_raises_template_not_found():
    provider = _make_user("provider@example.com")

    with pytest.raises(SurveyNotFound) as error:
        SurveyService().create_from_template(provider, "no-such-template")

    assert str(error.value) == "Template not found."
    assert not Survey.objects.exists()


def test_a_respondent_is_refused():
    respondent = _make_user("respondent@example.com", UserType.RESPONDENT)

    with pytest.raises(UnauthorizedAction):
        SurveyService().create_from_template(respondent, "course-feedback")

    assert not Survey.objects.exists()
