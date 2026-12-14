import csv
import math
import os
import platform
import re
import secrets
import statistics
import subprocess
import time
from pathlib import Path

import django
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Count
from django.test import Client
from django.urls import resolve, reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.models import (
    RespondentProfile,
    Response,
    ResponseDraft,
    SentimentAnalysisResult,
    Survey,
    User,
)
from core.enums import (
    AccountStatus,
    Gender,
    Governorate,
    Interest,
    QuestionType,
    SurveyStatus,
    UserType,
)
from services.question_service import QuestionService
from services.survey_review_service import SurveyReviewService
from services.survey_service import SurveyService
from services.targeting_service import TargetingService

DOMAIN = "timing.smartsurvey.test"
SURVEY_TITLE = "[Timing] NFR-01 measurement"
SURVEY_DESCRIPTION = "Made and rolled back by measure_api_timing. Not a real survey."
OPEN_TEXT_ANSWER = "Timing check answer."
RATING_ANSWER = 3
ACTIVE_MS = 5_000
WARM_UP = 2
MIN_RUNS = 5
LIMIT_MS = 2_000.0
TARGET_PERCENT = 95.0
BODY_CHARS = 200

# Each throttled request gets its own client address, so no scope reaches its limit.
TOKEN_ADDRESS = "10.83.1.{}"
REFRESH_ADDRESS = "10.83.2.{}"

# The measurement survey: 4 multiple choice (the second is the attention check),
# 1 multiple answers, 3 rating, 2 open text.
QUESTIONS = (
    ("Which device do you use most?", QuestionType.MULTIPLE_CHOICE, False),
    ('To show that you are reading, choose "Agree".', QuestionType.MULTIPLE_CHOICE, True),
    ("How often do you answer surveys?", QuestionType.MULTIPLE_CHOICE, False),
    ("When do you usually answer?", QuestionType.MULTIPLE_CHOICE, False),
    ("Which topics interest you?", QuestionType.MULTI_SELECT, False),
    ("The survey was clear.", QuestionType.RATING_SCALE, False),
    ("The survey was short enough.", QuestionType.RATING_SCALE, False),
    ("The questions were relevant.", QuestionType.RATING_SCALE, False),
    ("What did you like?", QuestionType.OPEN_TEXT, False),
    ("What would you change?", QuestionType.OPEN_TEXT, False),
)
OPTIONS = {
    0: ["Phone", "Laptop", "Tablet", "Desktop"],
    1: ["Agree", "Neutral", "Disagree", "No answer"],
    2: ["Daily", "Weekly", "Monthly", "Rarely"],
    3: ["Morning", "Noon", "Evening", "Night"],
    4: ["Health", "Sport", "Education", "Technology"],
}

# Section A: number, method, path pattern, expected status.
API_ROWS = (
    (1, "POST", "/api/v1/auth/token/", 200),
    (2, "POST", "/api/v1/auth/token/refresh/", 200),
    (3, "GET", "/api/v1/me/", 200),
    (4, "GET", "/api/v1/me/profile/", 200),
    (5, "GET", "/api/v1/profile/options/", 200),
    (6, "GET", "/api/v1/surveys/eligible/", 200),
    (7, "GET", "/api/v1/surveys/<id>/", 200),
    (8, "GET", "/api/v1/invitations/<token>/", 200),
    (9, "PUT", "/api/v1/surveys/<id>/draft/", 200),
    (10, "GET", "/api/v1/surveys/<id>/draft/", 200),
    (11, "POST", "/api/v1/surveys/<id>/responses/", 201),
    (12, "GET", "/api/v1/me/responses/", 200),
)

# Section B: informational web pages of the largest survey's owner.
WEB_PAGES = (
    ("survey_list", "surveys:survey_list", False),
    ("analytics_dashboard", "analysis:analytics_dashboard", True),
    ("response_list", "analysis:response_list", True),
    ("response_export_csv", "analysis:response_export_csv", True),
)
SHAREABLE = (SurveyStatus.PUBLISHED, SurveyStatus.PAUSED, SurveyStatus.CLOSED)

CSV_FIELDS = ("part", "row", "request", "run", "status", "ms")


def nearest_rank(values, percent):
    """Return the nearest-rank percentile of values."""
    ordered = sorted(values)
    rank = max(1, math.ceil(percent / 100 * len(ordered)))
    return ordered[rank - 1]


def row_counts():
    """Return the row counts that must not change."""
    return {
        "User": User.objects.count(),
        "Survey": Survey.objects.count(),
        "Response": Response.objects.count(),
        "ResponseDraft": ResponseDraft.objects.count(),
        "SentimentAnalysisResult": SentimentAnalysisResult.objects.count(),
    }


class Command(BaseCommand):
    """Times the respondent REST API (NFR-01) and rolls back everything it creates."""

    help = (
        "Time the respondent REST API on this database (NFR-01): a temporary survey and "
        "accounts are made through the real services, every request is timed through the "
        "in-process test client, and all of it is rolled back. Writes timings.csv and "
        "summary.md. Needs DEBUG on."
    )

    def add_arguments(self, parser):
        """Declare the command options."""
        parser.add_argument(
            "--runs", type=int, default=30,
            help=f"Timed calls per row (default 30, minimum {MIN_RUNS}).",
        )
        parser.add_argument(
            "--output",
            default=None,
            help="Output folder (default <repository>/evaluation/results/nfr01).",
        )

    def handle(self, *args, **options):
        """Measure, check the row counts, write and print the results."""
        if not settings.DEBUG:
            raise CommandError("measure_api_timing runs only with DEBUG on.")
        runs = options["runs"]
        if runs < MIN_RUNS:
            raise CommandError(f"--runs must be at least {MIN_RUNS}.")
        default_output = Path(settings.BASE_DIR).parent / "evaluation" / "results" / "nfr01"
        output = Path(options["output"]) if options["output"] else default_output

        self.runs = runs
        self.host = self._request_host()
        before = row_counts()
        database = self._database_counts()
        largest = self._largest_survey()
        self.stdout.write("Row counts before: " + self._format_counts(before))

        records = []
        try:
            # One transaction for everything the run creates; it is always rolled back.
            with transaction.atomic():
                try:
                    records.extend(self._measure_api())
                    records.extend(self._measure_web(largest))
                finally:
                    transaction.set_rollback(True)
        finally:
            after = row_counts()
            self.stdout.write("Row counts after:  " + self._format_counts(after))
            if after != before:
                raise CommandError(
                    "Row counts differ after the rollback: before "
                    + self._format_counts(before) + "; after " + self._format_counts(after) + "."
                )

        summary = self._summary(records, database, largest)
        self._write(output, records, summary)
        self.stdout.write(f"Wrote {output / 'timings.csv'} and {output / 'summary.md'}.")

    # ----- setup -----------------------------------------------------------------------

    def _request_host(self):
        """Return a host name the server accepts for in-process requests."""
        hosts = [host for host in settings.ALLOWED_HOSTS if host and host != "*"]
        if not hosts or "*" in settings.ALLOWED_HOSTS:
            return "localhost"
        host = hosts[0]
        return host[1:] if host.startswith(".") else host

    def _database_counts(self):
        """Return users by role, surveys by status and responses, before the run."""
        users = dict(User.objects.values_list("user_type").annotate(n=Count("pk")))
        surveys = dict(Survey.objects.values_list("status").annotate(n=Count("pk")))
        return {
            "users": {label: users.get(value, 0) for value, label in UserType.choices},
            "surveys": {label: surveys.get(value, 0) for value, label in SurveyStatus.choices},
            "responses": Response.objects.count(),
        }

    def _largest_survey(self):
        """Return (owner, survey id, responses) of the shareable survey with the most responses."""
        survey = (
            Survey.objects.filter(status__in=SHAREABLE)
            .annotate(n=Count("responses"))
            .filter(n__gt=0)
            .order_by("-n", "survey_id")
            .select_related("provider")
            .first()
        )
        if survey is None:
            return None
        return survey.provider, survey.survey_id, survey.n

    def _account(self, user_type, label):
        """Create one temporary active account with a random password; return (user, password)."""
        password = secrets.token_urlsafe(16)
        user = User.objects.create_user(
            email=f"{label}-{secrets.token_hex(4)}@{DOMAIN}",
            password=password,
            name=f"Timing {label}",
            user_type=user_type,
            account_status=AccountStatus.ACTIVE,
            email_verified=True,
        )
        return user, password

    def _respondent(self, number):
        """Create a temporary respondent with a complete profile; return (user, password)."""
        user, password = self._account(UserType.RESPONDENT, f"respondent-{number:02d}")
        RespondentProfile.objects.create(
            user=user,
            age=30,
            gender=Gender.FEMALE,
            region=Governorate.values[0],
            interests=list(Interest.values),
        )
        return user, password

    def _build_survey(self):
        """Create, target, submit and approve the measurement survey through the services.

        Returns the survey id and its questions as (question_id, question_type, [option ids]).
        """
        provider, _ = self._account(UserType.SERVICE_PROVIDER, "provider")
        admin, _ = self._account(UserType.ADMIN, "admin")
        survey_service = SurveyService()
        survey_id = survey_service.create_survey(
            provider, SURVEY_TITLE, SURVEY_DESCRIPTION
        ).survey_id

        question_service = QuestionService()
        for index, (text, question_type, attention) in enumerate(QUESTIONS):
            extra = {}
            if index in OPTIONS:
                extra["options"] = OPTIONS[index]
            if attention:
                extra["is_attention_check"] = True
                extra["expected_option_index"] = 0
            question_service.add_question_with_options(
                provider, survey_id, text, question_type, True, index, **extra
            )

        TargetingService().save_criteria(provider, survey_id)
        survey_service.submit_for_review(provider, survey_id)
        SurveyReviewService().approve(admin, survey_id)
        invite_token = survey_service.get_invitation(provider, survey_id)["survey"].invite_token

        questions = [
            (row["question_id"], row["question_type"], [o["option_id"] for o in row["options"]])
            for row in question_service.get_survey_question_rows(provider, survey_id)
        ]
        return survey_id, questions, invite_token

    def _answers(self, questions):
        """Return a valid answer for every question."""
        answers = []
        for question_id, question_type, option_ids in questions:
            if question_type == QuestionType.MULTIPLE_CHOICE:
                answers.append({"question_id": question_id, "selected_option_id": option_ids[0]})
            elif question_type == QuestionType.MULTI_SELECT:
                answers.append({"question_id": question_id, "selected_option_ids": option_ids[:2]})
            elif question_type == QuestionType.RATING_SCALE:
                answers.append({"question_id": question_id, "rating_value": RATING_ANSWER})
            else:
                answers.append({"question_id": question_id, "answer_value": OPEN_TEXT_ANSWER})
        return answers

    def _timings(self, questions):
        """Return one timing entry per question."""
        return [
            {"question_id": question_id, "active_ms": ACTIVE_MS}
            for question_id, _, _ in questions
        ]

    # ----- measuring -------------------------------------------------------------------

    def _api_client(self, access=None, address=None):
        """Return an APIClient, with a Bearer token and a client address when given."""
        extra = {"HTTP_HOST": self.host}
        if address:
            extra["REMOTE_ADDR"] = address
        client = APIClient(**extra)
        if access:
            client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        return client

    def _time(self, call):
        """Run call once; return (response, milliseconds, body)."""
        start = time.perf_counter()
        response = call()
        body = b"".join(response.streaming_content) if response.streaming else response.content
        elapsed = (time.perf_counter() - start) * 1000
        return response, round(elapsed, 1), body

    def _expect(self, label, response, body, expected):
        """Stop the run when the status is not the expected one."""
        if response.status_code != expected:
            text = body.decode("utf-8", errors="replace")[:BODY_CHARS]
            raise CommandError(
                f"Row {label}: expected {expected}, got {response.status_code}: {text}"
            )

    def _row(self, part, number, method, pattern, expected, call, check=None):
        """Run WARM_UP untimed and self.runs timed calls; return the records.

        call(i) makes the i-th call (0 .. WARM_UP + runs - 1).
        """
        records = []
        for i in range(WARM_UP + self.runs):
            response, ms, body = self._time(lambda: call(i))
            self._expect(number, response, body, expected)
            if check is not None:
                check(response)
            if i >= WARM_UP:
                records.append({
                    "part": part,
                    "row": number,
                    "request": f"{method} {pattern}",
                    "run": i - WARM_UP + 1,
                    "status": response.status_code,
                    "ms": ms,
                })
        return records

    def _measure_api(self):
        """Measure the twelve rows of Section A; return the records."""
        survey_id, questions, invite_token = self._build_survey()
        calls = WARM_UP + self.runs
        # One respondent per call of row 1; the same one submits once in row 11.
        respondents = [self._respondent(number) for number in range(1, calls + 1)]
        main_user = respondents[0][0]
        answers = self._answers(questions)
        timings = self._timings(questions)
        survey_path = f"/api/v1/surveys/{survey_id}/"
        tokens = []
        records = []

        def token(i):
            user, password = respondents[i]
            response = self._api_client(address=TOKEN_ADDRESS.format(i + 1)).post(
                "/api/v1/auth/token/", {"email": user.email, "password": password}, format="json"
            )
            if response.status_code == 200:
                tokens.append(response.json())
            return response

        records += self._row("api", 1, *API_ROWS[0][1:], token)
        main_access = tokens[0]["access"]

        def refresh(i):
            return self._api_client(address=REFRESH_ADDRESS.format(i + 1)).post(
                "/api/v1/auth/token/refresh/", {"refresh": tokens[i]["refresh"]}, format="json"
            )

        records += self._row("api", 2, *API_ROWS[1][1:], refresh)

        signed_in = self._api_client(access=main_access)
        anonymous = self._api_client()

        def contains_survey(response):
            if survey_id not in [item["id"] for item in response.json()]:
                raise CommandError("Row 6: the measurement survey is not in the eligible list.")

        def names_survey(response):
            if response.json().get("survey_id") != survey_id:
                raise CommandError("Row 8: the invitation does not name the measurement survey.")

        draft_body = {"answers": answers, "timings": timings}
        steps = (
            (3, lambda i: signed_in.get("/api/v1/me/"), None),
            (4, lambda i: signed_in.get("/api/v1/me/profile/"), None),
            (5, lambda i: anonymous.get("/api/v1/profile/options/"), None),
            (6, lambda i: signed_in.get("/api/v1/surveys/eligible/"), contains_survey),
            (7, lambda i: signed_in.get(survey_path), None),
            (8, lambda i: signed_in.get(f"/api/v1/invitations/{invite_token}/"), names_survey),
            (9, lambda i: signed_in.put(survey_path + "draft/", draft_body, format="json"), None),
            (10, lambda i: signed_in.get(survey_path + "draft/"), None),
        )
        for number, call, check in steps:
            records += self._row("api", number, *API_ROWS[number - 1][1:], call, check)

        def submit(i):
            client = self._api_client(access=tokens[i]["access"])
            body = {"answers": answers, "timings": timings, "device_id": secrets.token_hex(16)}
            return client.post(survey_path + "responses/", body, format="json")

        records += self._row("api", 11, *API_ROWS[10][1:], submit)
        if main_user.responses.count() != 1:
            raise CommandError("Row 12: the signed-in respondent has not submitted.")
        records += self._row(
            "api", 12, *API_ROWS[11][1:], lambda i: signed_in.get("/api/v1/me/responses/")
        )
        return records

    def _measure_web(self, largest):
        """Measure the informational web pages of Section B; return the records."""
        if largest is None:
            self.stdout.write(
                "Web pages: skipped, no published, paused or closed survey has responses."
            )
            return []
        owner, survey_id, _ = largest
        client = Client(HTTP_HOST=self.host)
        client.force_login(owner)
        records = []
        for name, url_name, needs_survey in WEB_PAGES:
            path = reverse(url_name, args=[survey_id] if needs_survey else [])
            pattern = "/" + re.sub(r"<(?:\w+:)?\w+>", "<id>", resolve(path).route)
            records += self._row("web", name, "GET", pattern, 200, lambda i: client.get(path))
        return records

    # ----- results ---------------------------------------------------------------------

    def _table(self, records, part):
        """Return the rows of one part's table."""
        rows, order = {}, []
        for record in records:
            if record["part"] != part:
                continue
            key = (record["row"], record["request"])
            if key not in rows:
                rows[key] = []
                order.append(key)
            rows[key].append(record["ms"])
        return [
            (
                row, request, len(values), statistics.median(values),
                nearest_rank(values, 95), max(values),
                sum(1 for value in values if value > LIMIT_MS),
            )
            for (row, request), values in ((key, rows[key]) for key in order)
        ]

    def _markdown_table(self, table):
        """Return a markdown table."""
        lines = [
            "| Row | Request | Count | Median ms | P95 ms | Max ms | Over 2,000 ms |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
        for row, request, count, median, p95, high, over in table:
            lines.append(
                f"| {row} | `{request}` | {count} | {median:.1f} | {p95:.1f} | {high:.1f} | {over} |"
            )
        return lines

    def _verdict(self, records):
        """Return the NFR-01 verdict line over every timed API call."""
        api = [record["ms"] for record in records if record["part"] == "api"]
        within = sum(1 for value in api if value <= LIMIT_MS)
        percent = within * 100 / len(api)
        met = "MET" if percent >= TARGET_PERCENT else "NOT MET"
        return (
            f"NFR-01: {within} of {len(api)} API requests ({percent:.1f}%) answered within "
            f"2,000 ms; target 95%: {met}."
        )

    def _git_commit(self):
        """Return the short commit of the repository, or "unknown"."""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=Path(settings.BASE_DIR).parent, capture_output=True, text=True, timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            return "unknown"
        commit = result.stdout.strip()
        return commit if result.returncode == 0 and commit else "unknown"

    def _summary(self, records, database, largest):
        """Return the summary.md text, and print the tables and the verdict."""
        now = timezone.localtime(timezone.now())
        api_table = self._markdown_table(self._table(records, "api"))
        verdict = self._verdict(records)
        users = ", ".join(f"{label} {n}" for label, n in database["users"].items())
        surveys = ", ".join(f"{label} {n}" for label, n in database["surveys"].items())

        lines = [
            "# NFR-01 measurement: API response time",
            "",
            f"- Date and time: {now:%Y-%m-%d %H:%M} ({settings.TIME_ZONE})",
            f"- Git commit: {self._git_commit()}",
            f"- Python {platform.python_version()}, Django {django.get_version()}",
            f"- Platform: {platform.platform()}",
            f"- Processor: {platform.processor() or 'unknown'}",
            f"- CPU count: {os.cpu_count()}",
            f"- Database: users {users}; surveys {surveys}; responses {database['responses']}",
            f"- Timed calls per row (--runs): {self.runs}, after {WARM_UP} warm-up calls",
            "",
            "## API (Section A, the NFR-01 verdict)",
            "",
            *api_table,
            "",
        ]
        self.stdout.write("\nAPI")
        for line in api_table:
            self.stdout.write(line)

        lines += ["## Web pages (Section B, informational)", ""]
        self.stdout.write("\nWeb pages")
        if largest is None:
            skipped = "Skipped: no published, paused or closed survey has responses."
            lines += [skipped, ""]
            self.stdout.write(skipped)
        else:
            heading = f"Pages of the largest survey ({largest[2]} responses), opened as its owner."
            web_table = self._markdown_table(self._table(records, "web"))
            lines += [heading, "", *web_table, ""]
            self.stdout.write(heading)
            for line in web_table:
                self.stdout.write(line)

        lines += [
            "## Verdict",
            "",
            verdict,
            "",
            "## Method and limits",
            "",
            "- In-process test client: the HTTP server and the network are not in the time. "
            "On one machine they add little, but the number is the server's processing time.",
            "- One client, no concurrent load.",
            "- Registration is not measured, because it sends a real email.",
            "- The web pages are informational and not part of the verdict.",
            "- The measurement survey and accounts are created and rolled back: nothing measured "
            "stays in the database.",
            "",
        ]
        self.stdout.write("")
        self.stdout.write(verdict)
        return "\n".join(lines)

    def _write(self, output, records, summary):
        """Write timings.csv and summary.md."""
        output.mkdir(parents=True, exist_ok=True)
        with open(output / "timings.csv", "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
            writer.writeheader()
            writer.writerows(records)
        (output / "summary.md").write_text(summary, encoding="utf-8")

    def _format_counts(self, counts):
        """Return the counts on one line."""
        return ", ".join(f"{name} {n}" for name, n in counts.items())
