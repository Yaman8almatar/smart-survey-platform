from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings

from apps.core.models import Answer, Question, RespondentProfile, Response, Survey, User
from core.enums import AccountStatus, QuestionType, SurveyStatus, UserType
from services.quality_service import QualityService

COMMAND = "build_showcase_survey"
DOMAIN = "@showcase.smartsurvey.test"
PROVIDER_EMAIL = "provider@demo.com"
ADMIN_EMAIL = "admin@demo.com"
RESPONDENT_EMAIL = "respondent@demo.com"
TITLE = "[Showcase] Campus bus service"
T1 = "الباص صار يصل في موعده والسائقون محترمون، الخدمة ممتازة."
T2 = "الباص يتأخر كل يوم والازدحام لا يحتمل، تجربة سيئة جداً."
T3 = "أستخدم الباص مرتين في الأسبوع من السكن إلى الكلية."

QUESTIONS = (
    ("How often do you use the campus bus?", QuestionType.MULTIPLE_CHOICE, True),
    ('To show that you are reading, choose "Agree" for this question.',
     QuestionType.MULTIPLE_CHOICE, True),
    ("The bus arrives on time.", QuestionType.RATING_SCALE, True),
    ("The bus is clean.", QuestionType.RATING_SCALE, True),
    ("The drivers are polite.", QuestionType.RATING_SCALE, True),
    ("There is usually a free seat.", QuestionType.RATING_SCALE, True),
    ("The fare is fair.", QuestionType.RATING_SCALE, True),
    ("What would you change about the bus service?", QuestionType.OPEN_TEXT, False),
)

# The brief's table (TASK-71 D): respondent label, flags, score, band.
TABLE = (
    ("respondent", [], 100, "CLEAN"),
    ("showcase-01", [], 100, "CLEAN"),
    ("showcase-02", [], 100, "CLEAN"),
    ("showcase-03", ["SPEEDING"], 70, "CHECK"),
    ("showcase-04", ["STRAIGHT_LINING"], 90, "CHECK"),
    ("showcase-05", ["ATTENTION_FAILED"], 60, "CHECK"),
    ("showcase-06", ["DUPLICATE_DEVICE"], 80, "CHECK"),
    ("showcase-07", ["DUPLICATE_DEVICE"], 80, "CHECK"),
    ("showcase-08", ["SIGNALS_MISSING"], 70, "CHECK"),
    ("showcase-09", ["ATTENTION_FAILED", "SPEEDING"], 30, "LOW"),
)


def make_demo_accounts():
    provider = User.objects.create_user(
        email=PROVIDER_EMAIL, password="provider-pass", name="Demo provider",
        user_type=UserType.SERVICE_PROVIDER,
    )
    admin = User.objects.create_user(
        email=ADMIN_EMAIL, password="admin-pass", name="Demo admin", user_type=UserType.ADMIN,
    )
    respondent = User.objects.create_user(
        email=RESPONDENT_EMAIL, password="respondent-pass", name="Demo respondent",
        user_type=UserType.RESPONDENT,
    )
    RespondentProfile.objects.create(
        user=respondent, age=22, gender="FEMALE", region="DAMASCUS", interests=["HEALTH"],
    )
    return provider, admin, respondent


def run(*args):
    out = StringIO()
    call_command(COMMAND, *args, stdout=out)
    return out.getvalue()


def build(*args):
    with override_settings(DEBUG=True):
        return run(*args)


def showcase_survey():
    return Survey.objects.get(provider__email=PROVIDER_EMAIL, title=TITLE)


def responses_in_order(survey):
    return list(Response.objects.filter(survey=survey).order_by("response_id"))


def label(response):
    return response.respondent.email.split("@")[0]


@pytest.mark.django_db
def test_run_builds_published_survey_questions_responses_and_inactive_users():
    provider, _admin, respondent = make_demo_accounts()

    output = build()

    survey = showcase_survey()
    assert survey.provider == provider
    assert survey.status == SurveyStatus.PUBLISHED
    questions = list(Question.objects.filter(survey=survey).order_by("order_index"))
    assert [(q.order_index, q.question_text, q.question_type, q.is_required)
            for q in questions] == [
        (index, text, kind, required) for index, (text, kind, required) in enumerate(QUESTIONS)
    ]
    assert [o.option_text for o in questions[0].options.order_by("option_id")] == [
        "Daily", "Weekly", "Rarely", "Never",
    ]
    assert questions[1].is_attention_check
    assert questions[1].expected_option.option_text == "Agree"

    assert Response.objects.filter(survey=survey).count() == 10
    showcase_users = User.objects.filter(email__endswith=DOMAIN)
    assert showcase_users.count() == 9
    assert not showcase_users.filter(is_active=True).exists()
    assert sorted(u.name for u in showcase_users) == [
        f"Showcase respondent {n:02d}" for n in range(1, 10)
    ]
    assert all(not u.has_usable_password() for u in showcase_users)
    assert all(u.respondent_profile.is_complete() for u in showcase_users)
    assert Response.objects.filter(respondent=respondent).count() == 1
    assert f"Showcase survey id: {survey.survey_id}" in output


@pytest.mark.django_db
def test_each_response_gets_the_flags_score_and_band_of_the_table():
    provider, _admin, _respondent = make_demo_accounts()
    build()
    survey = showcase_survey()

    evaluation = QualityService().evaluate_survey(provider, survey.survey_id)
    verdicts = {entry["response_id"]: entry for entry in evaluation["responses"]}
    actual = [
        (label(r), verdicts[r.response_id]["flags"], verdicts[r.response_id]["score"],
         verdicts[r.response_id]["band"])
        for r in responses_in_order(survey)
    ]
    assert actual == list(TABLE)
    assert evaluation["band_counts"] == {"CLEAN": 3, "CHECK": 6, "LOW": 1}


@pytest.mark.django_db
def test_texts_are_stored_as_written_on_responses_one_to_three_only():
    make_demo_accounts()
    output = build()
    survey = showcase_survey()

    texts = [
        list(Answer.objects.filter(
            response=r, question__question_type=QuestionType.OPEN_TEXT
        ).values_list("answer_value", flat=True))
        for r in responses_in_order(survey)
    ]
    assert texts == [[T1], [T2], [T3]] + [[]] * 7
    for text, meant in ((T1, "positive"), (T2, "negative"), (T3, "neutral")):
        assert f"meant {meant}: {text}" in output


@pytest.mark.django_db
def test_second_run_is_refused():
    make_demo_accounts()
    build()

    with pytest.raises(CommandError, match=r"Showcase data exists\. Run --delete first\."):
        build()


@pytest.mark.django_db
def test_run_is_refused_when_only_a_showcase_user_exists():
    make_demo_accounts()
    User.objects.create_user(
        email="stray" + DOMAIN, password="stray-pass", name="Stray",
        user_type=UserType.RESPONDENT,
    )

    with pytest.raises(CommandError, match="Showcase data exists"):
        build()


@pytest.mark.django_db
@pytest.mark.parametrize("email", [PROVIDER_EMAIL, ADMIN_EMAIL, RESPONDENT_EMAIL])
def test_missing_demo_account_is_named(email):
    make_demo_accounts()
    User.objects.filter(email=email).delete()

    with pytest.raises(CommandError, match=f"{email}: the account does not exist"):
        build()
    assert not Survey.objects.filter(title=TITLE).exists()


@pytest.mark.django_db
@pytest.mark.parametrize("email", [PROVIDER_EMAIL, ADMIN_EMAIL, RESPONDENT_EMAIL])
def test_wrong_user_type_is_named(email):
    make_demo_accounts()
    wrong = UserType.ADMIN if email != ADMIN_EMAIL else UserType.SERVICE_PROVIDER
    User.objects.filter(email=email).update(user_type=wrong)

    with pytest.raises(CommandError, match=f"{email}: the account is {wrong}"):
        build()


@pytest.mark.django_db
@pytest.mark.parametrize("email", [PROVIDER_EMAIL, ADMIN_EMAIL, RESPONDENT_EMAIL])
@pytest.mark.parametrize(
    "change", [{"is_active": False}, {"account_status": AccountStatus.SUSPENDED}]
)
def test_inactive_demo_account_is_named(email, change):
    make_demo_accounts()
    User.objects.filter(email=email).update(**change)

    with pytest.raises(CommandError, match=f"{email}: the account is not active"):
        build()


@pytest.mark.django_db
def test_incomplete_respondent_profile_is_named():
    _provider, _admin, respondent = make_demo_accounts()
    RespondentProfile.objects.filter(user=respondent).update(interests=[])

    with pytest.raises(CommandError, match=f"{RESPONDENT_EMAIL}: the respondent profile"):
        build()


@pytest.mark.django_db
def test_missing_respondent_profile_is_named():
    _provider, _admin, respondent = make_demo_accounts()
    RespondentProfile.objects.filter(user=respondent).delete()

    with pytest.raises(CommandError, match=f"{RESPONDENT_EMAIL}: the respondent profile"):
        build()


@pytest.mark.django_db
@override_settings(DEBUG=False)
def test_run_is_refused_without_debug():
    make_demo_accounts()

    with pytest.raises(CommandError, match="DEBUG"):
        run()
    assert not Survey.objects.filter(title=TITLE).exists()


@pytest.mark.django_db
def test_delete_without_debug_removes_only_showcase_data():
    provider, admin, respondent = make_demo_accounts()
    other = Survey.objects.create(provider=provider, title="Other survey")
    other_question = Question.objects.create(
        survey=other, question_text="Q", question_type=QuestionType.OPEN_TEXT, order_index=0,
    )
    other_response = Response.objects.create(survey=other, respondent=respondent)
    Answer.objects.create(response=other_response, question=other_question, answer_value="x")
    build()

    with override_settings(DEBUG=False):
        output = run("--delete")

    assert "Deleted showcase surveys: 1, responses: 10, users: 9." in output
    assert not Survey.objects.filter(title=TITLE).exists()
    assert not User.objects.filter(email__endswith=DOMAIN).exists()
    assert set(User.objects.values_list("email", flat=True)) == {
        PROVIDER_EMAIL, ADMIN_EMAIL, RESPONDENT_EMAIL,
    }
    assert Survey.objects.filter(pk=other.pk).exists()
    assert list(Response.objects.values_list("pk", flat=True)) == [other_response.pk]
    assert Answer.objects.filter(response=other_response).count() == 1
    assert RespondentProfile.objects.filter(user=respondent).exists()


@pytest.mark.django_db
def test_delete_then_run_again_works():
    make_demo_accounts()
    build()
    run("--delete")

    build()
    assert Survey.objects.filter(title=TITLE).count() == 1


@pytest.mark.django_db
def test_command_changes_none_of_the_demo_accounts():
    make_demo_accounts()
    fields = ("email", "password", "name", "user_type", "account_status", "is_active")
    before = {u.email: [getattr(u, f) for f in fields] for u in User.objects.all()}
    profile_fields = (
        "age", "gender", "region", "interests", "education", "occupation", "marital_status",
    )
    profile_before = RespondentProfile.objects.filter(
        user__email=RESPONDENT_EMAIL
    ).values(*profile_fields).get()

    build()
    run("--delete")

    after = {
        u.email: [getattr(u, f) for f in fields]
        for u in User.objects.filter(email__in=before)
    }
    assert after == before
    assert RespondentProfile.objects.filter(
        user__email=RESPONDENT_EMAIL
    ).values(*profile_fields).get() == profile_before


@pytest.mark.django_db
def test_same_seed_gives_same_ratings():
    make_demo_accounts()

    def ratings():
        return list(
            Answer.objects.filter(response__survey__title=TITLE, rating_value__isnull=False)
            .order_by("response__response_id", "question__order_index")
            .values_list("rating_value", flat=True)
        )

    build("--seed", "11")
    first = ratings()
    run("--delete")
    build("--seed", "11")
    assert ratings() == first
