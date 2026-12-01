import random
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.core.models import RespondentProfile, Response, ResponseDraft, Survey, User
from core.enums import (
    AccountStatus,
    Education,
    Gender,
    Governorate,
    Interest,
    MaritalStatus,
    Occupation,
    QuestionType,
    UserType,
)
from services.quality_rules import (
    ATTENTION_FAILED,
    CHECK,
    CLEAN,
    DUPLICATE_DEVICE,
    LOW,
    SIGNALS_MISSING,
    SPEEDING,
    STRAIGHT_LINING,
)
from services.quality_service import QualityService
from services.question_service import QuestionService
from services.response_service import ResponseService
from services.survey_review_service import SurveyReviewService
from services.survey_service import SurveyService
from services.targeting_service import TargetingService

PROVIDER_EMAIL = "provider@demo.com"
ADMIN_EMAIL = "admin@demo.com"
RESPONDENT_EMAIL = "respondent@demo.com"
DOMAIN = "showcase.smartsurvey.test"
SHOWCASE_COUNT = 9
PREFER_NOT_TO_SAY = "PREFER_NOT_TO_SAY"

SURVEY_TITLE = "[Showcase] Campus bus service"
SURVEY_DESCRIPTION = (
    "Test data made by build_showcase_survey: one example of each quality signal and each "
    "sentiment label. Not real responses."
)
USAGE_TEXT = "How often do you use the campus bus?"
USAGE_OPTIONS = ["Daily", "Weekly", "Rarely", "Never"]
ATTENTION_TEXT = 'To show that you are reading, choose "Agree" for this question.'
ATTENTION_OPTIONS = ["Agree", "Neutral", "Disagree"]
RATING_TEXTS = (
    "The bus arrives on time.",
    "The bus is clean.",
    "The drivers are polite.",
    "There is usually a free seat.",
    "The fare is fair.",
)
OPEN_TEXT = "What would you change about the bus service?"

CAREFUL_MS = (6_000, 9_000)
CAREFUL_TEXT_MS = (20_000, 40_000)
SPEEDER_MS = (600, 1_500)
STRAIGHT_RATING = 3
# Wall time beyond the summed active time, so the server's wall-time check holds.
WALL_MARGIN = timedelta(seconds=60)

# The texts and the label each is meant to show; the analysis worker sets the real label.
T1 = "الباص صار يصل في موعده والسائقون محترمون، الخدمة ممتازة."
T2 = "الباص يتأخر كل يوم والازدحام لا يحتمل، تجربة سيئة جداً."
T3 = "أستخدم الباص مرتين في الأسبوع من السكن إلى الكلية."
TEXTS = ((T1, "positive"), (T2, "negative"), (T3, "neutral"))

# The ten responses in order. respondent None is respondent@demo.com, otherwise showcase-NN.
# timing: "careful", "speeder" or None (no draft, no timings, no device id).
# device: "own" (its own id) or "shared" (the one id of responses 7 and 8).
RESPONSES = (
    {"respondent": None, "attention": "Agree", "straight": False, "text": T1,
     "timing": "careful", "device": "own", "flags": (), "score": 100, "band": CLEAN},
    {"respondent": 1, "attention": "Agree", "straight": False, "text": T2,
     "timing": "careful", "device": "own", "flags": (), "score": 100, "band": CLEAN},
    {"respondent": 2, "attention": "Agree", "straight": False, "text": T3,
     "timing": "careful", "device": "own", "flags": (), "score": 100, "band": CLEAN},
    {"respondent": 3, "attention": "Agree", "straight": False, "text": None,
     "timing": "speeder", "device": "own", "flags": (SPEEDING,), "score": 70, "band": CHECK},
    {"respondent": 4, "attention": "Agree", "straight": True, "text": None,
     "timing": "careful", "device": "own", "flags": (STRAIGHT_LINING,), "score": 90,
     "band": CHECK},
    {"respondent": 5, "attention": "Disagree", "straight": False, "text": None,
     "timing": "careful", "device": "own", "flags": (ATTENTION_FAILED,), "score": 60,
     "band": CHECK},
    {"respondent": 6, "attention": "Agree", "straight": False, "text": None,
     "timing": "careful", "device": "shared", "flags": (DUPLICATE_DEVICE,), "score": 80,
     "band": CHECK},
    {"respondent": 7, "attention": "Agree", "straight": False, "text": None,
     "timing": "careful", "device": "shared", "flags": (DUPLICATE_DEVICE,), "score": 80,
     "band": CHECK},
    {"respondent": 8, "attention": "Agree", "straight": False, "text": None,
     "timing": None, "device": None, "flags": (SIGNALS_MISSING,), "score": 70, "band": CHECK},
    {"respondent": 9, "attention": "Disagree", "straight": False, "text": None,
     "timing": "speeder", "device": "own", "flags": (ATTENTION_FAILED, SPEEDING), "score": 30,
     "band": LOW},
)


def showcase_email(number):
    """Return the address of showcase respondent number."""
    return f"showcase-{number:02d}@{DOMAIN}"


class Command(BaseCommand):
    """Builds one showcase survey with one example of each quality signal and sentiment label."""

    help = (
        "Build one published '[Showcase]' survey owned by " + PROVIDER_EMAIL + ", approved by "
        + ADMIN_EMAIL + ", with 10 test responses (" + RESPONDENT_EMAIL + " and showcase-NN@"
        + DOMAIN + ") that show each quality signal and each sentiment label once, through "
        "the real services. Fails if any verdict differs. A run needs DEBUG on; --delete "
        "runs on any database."
    )

    def add_arguments(self, parser):
        """Declare the command options."""
        parser.add_argument("--seed", type=int, default=7, help="Random seed (default 7).")
        parser.add_argument(
            "--delete",
            action="store_true",
            help=(
                f"Delete the showcase survey of {PROVIDER_EMAIL} and every user whose email "
                f"ends in @{DOMAIN}, and nothing else."
            ),
        )

    def handle(self, *args, **options):
        """Build the showcase survey, or delete it with --delete."""
        # The cleanup must work on any database, so --delete skips the DEBUG check.
        if options["delete"]:
            self._delete()
            return

        if not settings.DEBUG:
            raise CommandError("build_showcase_survey runs only with DEBUG on.")
        provider = self._demo_account(PROVIDER_EMAIL, UserType.SERVICE_PROVIDER)
        admin = self._demo_account(ADMIN_EMAIL, UserType.ADMIN)
        respondent = self._demo_account(RESPONDENT_EMAIL, UserType.RESPONDENT)
        self._ensure_complete_profile(respondent)
        if (
            Survey.objects.filter(provider=provider, title=SURVEY_TITLE).exists()
            or User.objects.filter(email__iendswith=f"@{DOMAIN}").exists()
        ):
            raise CommandError("Showcase data exists. Run --delete first.")

        rng = random.Random(options["seed"])
        # One transaction: a failure part-way leaves no showcase data behind.
        with transaction.atomic():
            survey_id, questions = self._build_survey(provider, admin)
            showcase_users = self._create_respondents(rng)
            expected_by_response = self._submit_all(
                rng, survey_id, questions, [respondent, *showcase_users]
            )
            # No showcase respondent can sign in or counts in a reach.
            User.objects.filter(
                email__iendswith=f"@{DOMAIN}", user_type=UserType.RESPONDENT
            ).update(is_active=False)

        evaluation = QualityService().evaluate_survey(provider, survey_id)
        self._report(survey_id, evaluation, expected_by_response)

    def _demo_account(self, email, user_type):
        """Return an existing demo account or stop with the reason it cannot be used."""
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            raise CommandError(f"{email}: the account does not exist.")
        if user.user_type != user_type:
            raise CommandError(
                f"{email}: the account is {user.user_type}, not {user_type}."
            )
        if not user.is_active or user.account_status != AccountStatus.ACTIVE:
            raise CommandError(f"{email}: the account is not active.")
        return user

    def _ensure_complete_profile(self, respondent):
        """Stop unless the demo respondent has a complete profile."""
        profile = RespondentProfile.objects.filter(user=respondent).first()
        if profile is None or not profile.is_complete():
            raise CommandError(f"{respondent.email}: the respondent profile is not complete.")

    def _delete(self):
        """Delete the showcase survey and the showcase users, and nothing else."""
        surveys = Survey.objects.filter(provider__email__iexact=PROVIDER_EMAIL, title=SURVEY_TITLE)
        users = User.objects.filter(email__iendswith=f"@{DOMAIN}")
        survey_count = surveys.count()
        response_count = Response.objects.filter(survey__in=surveys).count()
        user_count = users.count()
        # The cascade removes the survey's questions, responses and answers.
        surveys.delete()
        users.delete()
        self.stdout.write(
            f"Deleted showcase surveys: {survey_count}, responses: {response_count}, "
            f"users: {user_count}."
        )

    def _build_survey(self, provider, admin):
        """Create, target, submit and approve the survey through the services.

        Returns the survey id and the questions in order as
        (question_id, question_type, {option text: option id}).
        """
        survey_id = SurveyService().create_survey(
            provider, SURVEY_TITLE, SURVEY_DESCRIPTION
        ).survey_id

        question_service = QuestionService()
        question_service.add_question_with_options(
            provider, survey_id, USAGE_TEXT, QuestionType.MULTIPLE_CHOICE, True, 0,
            options=USAGE_OPTIONS,
        )
        question_service.add_question_with_options(
            provider, survey_id, ATTENTION_TEXT, QuestionType.MULTIPLE_CHOICE, True, 1,
            options=ATTENTION_OPTIONS,
            is_attention_check=True,
            expected_option_index=ATTENTION_OPTIONS.index("Agree"),
        )
        for index, text in enumerate(RATING_TEXTS, start=2):
            question_service.add_question_with_options(
                provider, survey_id, text, QuestionType.RATING_SCALE, True, index,
            )
        question_service.add_question_with_options(
            provider, survey_id, OPEN_TEXT, QuestionType.OPEN_TEXT, False, 2 + len(RATING_TEXTS),
        )

        TargetingService().save_criteria(provider, survey_id)
        # FR-12: a survey is published only through an admin's approval.
        SurveyService().submit_for_review(provider, survey_id)
        SurveyReviewService().approve(admin, survey_id)

        questions = [
            (
                row["question_id"],
                row["question_type"],
                {option["option_text"]: option["option_id"] for option in row["options"]},
            )
            for row in question_service.get_survey_question_rows(provider, survey_id)
        ]
        return survey_id, questions

    def _create_respondents(self, rng):
        """Create showcase-01..showcase-09 with complete profiles; return them in order."""
        users, profiles = [], []
        for number in range(1, SHOWCASE_COUNT + 1):
            user = User(
                email=showcase_email(number),
                name=f"Showcase respondent {number:02d}",
                user_type=UserType.RESPONDENT,
                account_status=AccountStatus.ACTIVE,
            )
            user.set_unusable_password()
            users.append(user)
            profiles.append(self._draw_profile(rng))

        users = User.objects.bulk_create(users)
        RespondentProfile.objects.bulk_create(
            RespondentProfile(user=user, **values) for user, values in zip(users, profiles)
        )
        return users

    def _draw_profile(self, rng):
        """Return complete profile values: every one of the seven details filled."""
        return {
            "age": rng.randint(18, 70),
            "gender": rng.choice([Gender.MALE, Gender.FEMALE]),
            "region": rng.choice(Governorate.values),
            "interests": rng.sample(Interest.values, rng.randint(1, 3)),
            "education": self._detail(rng, Education),
            "occupation": self._detail(rng, Occupation),
            "marital_status": self._detail(rng, MaritalStatus),
        }

    def _detail(self, rng, enum):
        """Return one real value of an optional profile detail."""
        return rng.choice([value for value in enum.values if value != PREFER_NOT_TO_SAY])

    def _submit_all(self, rng, survey_id, questions, respondents):
        """Send the ten responses through ResponseService; return {response_id: (label, row)}."""
        shared_device_id = self._device_id(rng)
        service = ResponseService()

        expected_by_response = {}
        for number, row in enumerate(RESPONSES, start=1):
            user = respondents[0] if row["respondent"] is None else respondents[row["respondent"]]
            answers = self._answers(rng, questions, row)
            if row["timing"] is None:
                # An app before FR-04: no start mark, no timings, no device id.
                response = service.submit_response(user, survey_id, answers)
            else:
                device_id = (
                    shared_device_id if row["device"] == "shared" else self._device_id(rng)
                )
                answered = {answer["question_id"] for answer in answers}
                timings = [
                    {"question_id": question_id,
                     "active_ms": self._active_ms(rng, row["timing"], question_type)}
                    for question_id, question_type, _ in questions
                    if question_id in answered
                ]
                service.save_draft(user, survey_id, [], timings=[])
                # There are no real minutes to wait, and the server checks the active time
                # against its own clock, so the start mark is moved back by the summed active
                # time plus a margin, as simulate_response_styles does.
                wall = timedelta(milliseconds=sum(t["active_ms"] for t in timings)) + WALL_MARGIN
                ResponseDraft.objects.filter(survey_id=survey_id, respondent=user).update(
                    started_at=timezone.now() - wall
                )
                response = service.submit_response(user, survey_id, answers, timings, device_id)
            expected_by_response[response.response_id] = (number, user.email.split("@")[0], row)
        return expected_by_response

    def _device_id(self, rng):
        """Return 32 lowercase hex characters from the seeded generator."""
        return f"{rng.getrandbits(128):032x}"

    def _active_ms(self, rng, timing, question_type):
        """Return the whole-millisecond active time of one question."""
        if timing == "speeder":
            return rng.randint(*SPEEDER_MS)
        if question_type == QuestionType.OPEN_TEXT:
            return rng.randint(*CAREFUL_TEXT_MS)
        return rng.randint(*CAREFUL_MS)

    def _answers(self, rng, questions, row):
        """Return the answers of one response."""
        (usage_id, _, usage_options), (attention_id, _, attention_options) = questions[:2]
        rating_ids = [question_id for question_id, _, _ in questions[2:2 + len(RATING_TEXTS)]]
        open_text_id = questions[2 + len(RATING_TEXTS)][0]

        if row["straight"]:
            ratings = [STRAIGHT_RATING] * len(rating_ids)
        else:
            # Careful ratings use at least two different values, so none is a straight line.
            ratings = [rng.randint(1, 5) for _ in rating_ids]
            while len(set(ratings)) < 2:
                ratings = [rng.randint(1, 5) for _ in rating_ids]

        answers = [
            {"question_id": usage_id,
             "selected_option_id": usage_options[rng.choice(USAGE_OPTIONS)]},
            {"question_id": attention_id,
             "selected_option_id": attention_options[row["attention"]]},
            *(
                {"question_id": question_id, "rating_value": rating}
                for question_id, rating in zip(rating_ids, ratings)
            ),
        ]
        if row["text"] is not None:
            answers.append({"question_id": open_text_id, "answer_value": row["text"]})
        return answers

    def _report(self, survey_id, evaluation, expected_by_response):
        """Print one line per response and the texts; fail if any verdict differs."""
        if evaluation["locked"]:
            raise CommandError("The showcase survey's results are locked.")

        verdicts = {entry["response_id"]: entry for entry in evaluation["responses"]}
        differences = []
        for response_id, (number, label, row) in sorted(
            expected_by_response.items(), key=lambda item: item[1][0]
        ):
            verdict = verdicts.get(response_id)
            if verdict is None:
                differences.append(f"response {number} ({label}) has no verdict")
                continue
            flags = ", ".join(verdict["flags"]) or "none"
            self.stdout.write(
                f"{number:>2}  {label:<16}  {flags:<28}  {verdict['score']!s:>3}  "
                f"{verdict['band']}"
            )
            expected = (list(row["flags"]), row["score"], row["band"])
            actual = (verdict["flags"], verdict["score"], verdict["band"])
            if actual != expected:
                differences.append(
                    f"response {number} ({label}) expected "
                    f"{', '.join(row['flags']) or 'none'} {row['score']} {row['band']}, "
                    f"got {flags} {verdict['score']} {verdict['band']}"
                )

        self.stdout.write(f"Showcase survey id: {survey_id}")
        for number, (text, meant) in enumerate(TEXTS, start=1):
            self.stdout.write(f"Text of response {number}, meant {meant}: {text}")
        self.stdout.write("The sentiment labels come from the analysis worker, not this command.")

        if differences:
            raise CommandError("Verdicts differ from the table: " + "; ".join(differences) + ".")
