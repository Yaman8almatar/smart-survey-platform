import csv
import re
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings

from apps.core.models import Response, ResponseDraft, SentimentAnalysisResult, Survey, User
from tests.commands.test_build_showcase_survey import make_demo_accounts

COMMAND = "measure_api_timing"
DOMAIN = "timing.smartsurvey.test"
RUNS = 5
VERDICT = re.compile(
    r"^NFR-01: (\d+) of (\d+) API requests \((\d+\.\d)%\) answered within 2,000 ms; "
    r"target 95%: (MET|NOT MET)\.$",
    re.MULTILINE,
)
# A JWT starts with the base64 of '{"' and has three dot-separated parts.
JWT = re.compile(r"eyJ[\w-]+\.[\w-]+\.[\w-]+")
EXPECTED_API_STATUS = {str(row): "200" for row in range(1, 13)} | {"11": "201"}
WEB_PAGES = {"survey_list", "analytics_dashboard", "response_list", "response_export_csv"}

pytestmark = pytest.mark.django_db


def counts():
    return {
        "User": User.objects.count(),
        "Survey": Survey.objects.count(),
        "Response": Response.objects.count(),
        "ResponseDraft": ResponseDraft.objects.count(),
        "SentimentAnalysisResult": SentimentAnalysisResult.objects.count(),
    }


def measure(tmp_path, *args):
    out = StringIO()
    with override_settings(DEBUG=True):
        call_command(COMMAND, "--output", str(tmp_path), *args, stdout=out)
    return out.getvalue()


def read_rows(tmp_path):
    with open(tmp_path / "timings.csv", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def build_showcase():
    make_demo_accounts()
    with override_settings(DEBUG=True):
        call_command("build_showcase_survey", stdout=StringIO())


def test_refuses_with_debug_off(tmp_path):
    with override_settings(DEBUG=False):
        with pytest.raises(CommandError, match="measure_api_timing runs only with DEBUG on."):
            call_command(COMMAND, "--output", str(tmp_path), stdout=StringIO())
    assert not (tmp_path / "timings.csv").exists()


def test_refuses_fewer_than_five_runs(tmp_path):
    with pytest.raises(CommandError, match="at least 5"):
        measure(tmp_path, "--runs", "4")
    assert not (tmp_path / "timings.csv").exists()


def test_leaves_the_row_counts_unchanged(tmp_path):
    before = counts()

    output = measure(tmp_path, "--runs", str(RUNS))

    assert counts() == before
    assert not User.objects.filter(email__iendswith=f"@{DOMAIN}").exists()
    assert not Survey.objects.filter(title="[Timing] NFR-01 measurement").exists()
    printed = re.findall(r"Row counts (?:before|after): +(.*)", output)
    assert len(printed) == 2 and printed[0] == printed[1]


def test_writes_both_files_without_accounts_or_tokens(tmp_path):
    measure(tmp_path, "--runs", str(RUNS))

    rows = read_rows(tmp_path)
    api = [row for row in rows if row["part"] == "api"]
    assert len(api) == 12 * RUNS
    assert {row["row"] for row in api} == set(EXPECTED_API_STATUS)
    for row in api:
        assert row["status"] == EXPECTED_API_STATUS[row["row"]]
        assert float(row["ms"]) >= 0
    assert sorted({int(row["run"]) for row in api}) == list(range(1, RUNS + 1))
    assert all(re.search(r"/\d+/", row["request"]) is None for row in rows)

    for name in ("timings.csv", "summary.md"):
        for line in (tmp_path / name).read_text(encoding="utf-8").splitlines():
            assert DOMAIN not in line
            assert JWT.search(line) is None


def test_summary_holds_the_verdict_line_and_the_limits(tmp_path):
    output = measure(tmp_path, "--runs", str(RUNS))

    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    match = VERDICT.search(summary)
    assert match is not None
    within, total, percent, verdict = match.groups()
    assert int(total) == 12 * RUNS
    assert percent == f"{int(within) * 100 / int(total):.1f}"
    assert verdict == ("MET" if float(percent) >= 95 else "NOT MET")
    assert match.group(0) in output
    for point in (
        "In-process test client",
        "One client, no concurrent load",
        "Registration is not measured, because it sends a real email",
        "The web pages are informational",
        "created and rolled back",
    ):
        assert point in summary


def test_web_part_is_skipped_without_a_survey_with_responses(tmp_path):
    output = measure(tmp_path, "--runs", str(RUNS))

    rows = read_rows(tmp_path)
    assert not [row for row in rows if row["part"] == "web"]
    assert len([row for row in rows if row["part"] == "api"]) == 12 * RUNS
    assert "Web pages: skipped" in output


def test_web_part_times_the_largest_survey_pages(tmp_path):
    build_showcase()
    survey = Survey.objects.get(title="[Showcase] Campus bus service")
    before = counts()

    measure(tmp_path, "--runs", str(RUNS))

    assert counts() == before
    rows = read_rows(tmp_path)
    web = [row for row in rows if row["part"] == "web"]
    assert len(web) == 4 * RUNS
    assert {row["row"] for row in web} == WEB_PAGES
    assert all(row["status"] == "200" for row in web)
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "largest survey (10 responses)" in summary
    for name in ("timings.csv", "summary.md"):
        text = (tmp_path / name).read_text(encoding="utf-8")
        assert f"/{survey.survey_id}/" not in text
