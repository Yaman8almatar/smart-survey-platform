import math
from datetime import timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from apps.api.exceptions import CORE_ERRORS
from core.enums import (
    Education,
    Gender,
    Governorate,
    Interest,
    MaritalStatus,
    Occupation,
    SurveyStatus,
)
from core.exceptions import NotEditable, SmartSurveyException, ValidationError
from services.question_service import QuestionService
from services.survey_service import SurveyService
from services.targeting_service import TargetingService

from .forms import QuestionForm, SurveyForm, TargetingListsForm
from .qr import qr_data_uri, qr_svg_bytes


def provider_dashboard(request):
    """Render the provider overview: figures, what needs attention and the newest surveys."""
    survey_items, response = _load_provider_survey_items_or_redirect(request)
    if response:
        return response

    surveys = [item["survey"] for item in survey_items]
    rows = [_survey_item_row(item) for item in survey_items]
    context = {
        "metrics": _dashboard_metrics(surveys),
        "attention": _needs_attention(rows),
        "recent_surveys": rows[:RECENT_SURVEYS],
    }
    return render(request, "surveys/provider_dashboard.html", context)


def survey_list(request):
    """Render provider surveys with status tabs, a title search and one actions menu each."""
    status = request.GET.get("status")
    status = status if status in SurveyStatus.values else None
    query = request.GET.get("q", "").strip()
    survey_items, response = _load_provider_survey_items_or_redirect(request, status, query)
    if response:
        return response

    counts = SurveyService().count_provider_surveys_by_status(request.user)
    context = {
        "surveys": [_survey_item_row(item) for item in survey_items],
        "status": status or "",
        "query": query,
        "tabs": _status_tabs(counts, status, query),
        "total_count": counts["ALL"],
        "collecting_count": counts[SurveyStatus.PUBLISHED.value],
    }
    return render(request, "surveys/survey_list.html", context)


def create_survey(request):
    """Render survey creation and delegate persistence to SurveyService."""
    _, response = _load_provider_surveys_or_redirect(request)
    if response:
        return response

    if request.method == "POST":
        form = SurveyForm(request.POST)
        if form.is_valid():
            try:
                survey = SurveyService().create_survey(
                    request.user,
                    form.cleaned_data["title"],
                    form.cleaned_data["description"],
                    **_survey_settings(form.cleaned_data),
                )
            except SmartSurveyException as error:
                _show_service_error(request, error)
            else:
                messages.success(request, "Survey created successfully.")
                return redirect("surveys:manage_questions", survey.survey_id)
    else:
        form = SurveyForm()

    return render(
        request,
        "surveys/create_survey.html",
        {"form": form, **_draft_steps(request, None, "details")},
    )


def edit_survey(request, survey_id):
    """Render survey editing and delegate draft updates to SurveyService."""
    surveys, response = _load_provider_surveys_or_redirect(request)
    if response:
        return response

    survey = _find_survey(surveys, survey_id)
    if survey is None:
        messages.error(request, "Survey not found.", extra_tags="danger")
        return redirect("surveys:survey_list")

    if request.method == "POST":
        form = SurveyForm(request.POST)
        if form.is_valid():
            try:
                SurveyService().update_survey(
                    request.user,
                    survey_id,
                    form.cleaned_data["title"],
                    form.cleaned_data["description"],
                    **_survey_settings(form.cleaned_data),
                )
            except SmartSurveyException as error:
                _show_service_error(request, error)
            else:
                messages.success(request, "Survey updated successfully.")
                return redirect("surveys:manage_questions", survey_id)
    else:
        form = SurveyForm(
            initial={
                "title": survey.title,
                "description": survey.description,
                "shuffle_questions": survey.shuffle_questions,
                "shuffle_options": survey.shuffle_options,
                "opens_on": survey.opens_on,
                "closes_on": survey.closes_on,
                "target_responses": survey.target_responses,
            }
        )

    context = {"form": form, "survey": _survey_row(survey)}
    if survey.can_edit():
        context.update(_draft_steps(request, survey_id, "details"))
    return render(request, "surveys/edit_survey.html", context)


def manage_questions(request, survey_id):
    """Render Question management and delegate changes to QuestionService."""
    surveys, response = _load_provider_surveys_or_redirect(request)
    if response:
        return response

    survey = _find_survey(surveys, survey_id)
    if survey is None:
        messages.error(request, "Survey not found.", extra_tags="danger")
        return redirect("surveys:survey_list")

    if request.method == "POST":
        form = QuestionForm(request.POST)
        if form.is_valid():
            try:
                # A new question goes to the end: one past the largest stored position.
                existing = QuestionService().get_survey_question_rows(request.user, survey_id)
                next_order = max((row["order_index"] for row in existing), default=-1) + 1
                QuestionService().add_question_with_options(
                    request.user,
                    survey_id,
                    form.cleaned_data["question_text"],
                    form.cleaned_data["question_type"],
                    form.cleaned_data["is_required"],
                    next_order,
                    form.cleaned_data["options"],
                    is_attention_check=form.cleaned_data["is_attention_check"],
                    expected_option_index=form.cleaned_data["expected_option"],
                    expected_rating=form.cleaned_data["expected_rating"],
                )
            except SmartSurveyException as error:
                _show_service_error(request, error)
            else:
                messages.success(request, "Question added successfully.")
                return redirect("surveys:manage_questions", survey_id)
    else:
        form = QuestionForm(initial={"is_required": True})

    questions = QuestionService().get_survey_question_rows(request.user, survey_id)
    attention_check_count = sum(1 for question in questions if question["is_attention_check"])
    context = {
        "survey": _survey_row(survey),
        "questions": questions,
        "form": form,
        "attention_check_count": attention_check_count,
        "attention_check_limit": QuestionService.MAX_ATTENTION_CHECKS,
        "attention_limit_reached": attention_check_count >= QuestionService.MAX_ATTENTION_CHECKS,
    }
    if survey.can_edit():
        context.update(_draft_steps(request, survey_id, "questions"))
    return render(request, "surveys/manage_questions.html", context)


@require_POST
def delete_question(request, survey_id, question_id):
    """Delete a draft-survey question through QuestionService."""
    response = _redirect_if_unauthenticated(request)
    if response:
        return response

    try:
        QuestionService().delete_question(request.user, question_id)
    except SmartSurveyException as error:
        _show_service_error(request, error)
    else:
        messages.success(request, "Question deleted successfully.")
    return redirect("surveys:manage_questions", survey_id)


@require_POST
def move_question(request, survey_id, question_id):
    """Move a draft-survey question up or down through QuestionService (FR-17)."""
    response = _redirect_if_unauthenticated(request)
    if response:
        return response

    try:
        QuestionService().move_question(
            request.user, question_id, request.POST.get("direction", "")
        )
    except SmartSurveyException as error:
        _show_service_error(request, error)
    return redirect("surveys:manage_questions", survey_id)


def preview_survey(request, survey_id):
    """Render the questions as respondents see them; the owner only, any status (FR-17)."""
    surveys, response = _load_provider_surveys_or_redirect(request)
    if response:
        return response

    survey = _find_survey(surveys, survey_id)
    if survey is None:
        messages.error(request, "Survey not found.", extra_tags="danger")
        return redirect("surveys:survey_list")

    context = {
        "survey": _survey_row(survey),
        "shuffle_questions": survey.shuffle_questions,
        "shuffle_options": survey.shuffle_options,
        "questions": QuestionService().get_survey_question_rows(request.user, survey_id),
        "rating_values": QuestionService.RATING_VALUES,
    }
    return render(request, "surveys/preview_survey.html", context)


def targeting_criteria(request, survey_id):
    """Render the W-03 targeting page and delegate saving and the first reach to TargetingService.

    The first reach is rendered in the page (D-118); site.js then asks targeting_reach 400 ms
    after each change.
    """
    surveys, response = _load_provider_surveys_or_redirect(request)
    if response:
        return response

    survey = _find_survey(surveys, survey_id)
    if survey is None:
        messages.error(request, "Survey not found.", extra_tags="danger")
        return redirect("surveys:survey_list")

    service = TargetingService()
    if request.method == "POST":
        form = TargetingListsForm(request.POST)
        if form.is_valid():
            try:
                service.save_criteria(
                    request.user, survey_id, **_criteria_kwargs(form.cleaned_data)
                )
            except ValidationError as error:
                # The form checks each field; only the min-above-max rule reaches here.
                form.add_error("age_min", str(error))
            except SmartSurveyException as error:
                _show_service_error(request, error)
                return redirect("surveys:survey_list")
            else:
                messages.success(request, "Targeting criteria saved successfully.")
                # Save and continue: to the submit page once a question exists.
                if QuestionService().get_survey_question_rows(request.user, survey_id):
                    return redirect("surveys:submit_for_review", survey_id)
                return redirect("surveys:manage_questions", survey_id)
        reach = {"state": "invalid", "count": None, "total": None, "percent": None}
    else:
        try:
            initial = service.get_criteria_initial(request.user, survey_id)
            reach = service.reach(request.user, survey_id, **_criteria_kwargs(initial))
        except SmartSurveyException as error:
            _show_service_error(request, error)
            return redirect("surveys:survey_list")
        form = TargetingListsForm(
            initial={**initial, "gender": initial.get("gender") or Gender.ANY}
        )

    context = {
        "survey": _survey_row(survey),
        "form": form,
        "reach": _reach_card(reach),
        "who_summary": _who_summary(
            form["gender"].value(), form["age_min"].value(), form["age_max"].value()
        ),
        "age_phrases": AGE_PHRASES,
    }
    if survey.can_edit():
        context.update(_draft_steps(request, survey_id, "targeting"))
    return render(request, "surveys/targeting_criteria.html", context)


@require_POST
def targeting_reach(request, survey_id):
    """Return the banded reach of the posted, unsaved criteria as JSON (W-03).

    Called by the targeting page while the provider edits; it never redirects, so every
    error is JSON {"error": code, "message"?}.
    """
    if not request.user.is_authenticated:
        return JsonResponse({"error": "not_authenticated"}, status=401)

    form = TargetingListsForm(request.POST)
    if not form.is_valid():
        field, errors = next(iter(form.errors.items()))
        return JsonResponse(
            {"error": "validation_error", "message": f"{field}: {errors[0]}"},
            status=400,
        )

    try:
        reach = TargetingService().reach(
            request.user, survey_id, **_criteria_kwargs(form.cleaned_data)
        )
    except SmartSurveyException as error:
        status, code = _json_error(error)
        return JsonResponse({"error": code, "message": str(error)}, status=status)
    return JsonResponse(reach)


def delete_survey(request, survey_id):
    """Render survey deletion confirmation and delegate deletion to SurveyService."""
    surveys, response = _load_provider_surveys_or_redirect(request)
    if response:
        return response

    survey = _find_survey(surveys, survey_id)
    if survey is None:
        messages.error(request, "Survey not found.", extra_tags="danger")
        return redirect("surveys:survey_list")

    if request.method == "POST":
        try:
            SurveyService().delete_survey(request.user, survey_id)
        except SmartSurveyException as error:
            _show_service_error(request, error)
        else:
            messages.success(request, "Survey deleted successfully.")
            return redirect("surveys:survey_list")

    return render(
        request,
        "surveys/survey_confirm_delete.html",
        {"survey": _survey_row(survey)},
    )


@require_http_methods(["GET", "POST"])
def submit_for_review(request, survey_id):
    """GET shows the submit confirmation (W-03, P-19); POST submits through SurveyService (FR-12).

    The reach is stored when an admin approves, so it may differ from the number shown here.
    """
    response = _redirect_if_unauthenticated(request)
    if response:
        return response

    service = SurveyService()
    if request.method == "POST":
        try:
            service.submit_for_review(request.user, survey_id)
        except SmartSurveyException as error:
            _show_service_error(request, error)
        else:
            messages.success(request, "Survey submitted for review.")
        return redirect("surveys:survey_list")

    try:
        # Raises what submitting would raise, so a survey that cannot be submitted never
        # reaches the page.
        preview = service.get_publish_preview(request.user, survey_id)
        survey = service.get_provider_survey(request.user, survey_id)
    except SmartSurveyException as error:
        _show_service_error(request, error)
        return redirect("surveys:survey_list")

    context = {
        "survey": _survey_row(survey),
        "question_count": preview["question_count"],
        **publish_summary_context(preview["criteria"], preview["reach"], survey),
    }
    if survey.can_edit():
        context.update(_draft_steps(request, survey_id, "submit"))
    return render(request, "surveys/publish_confirm.html", context)


def publish_summary_context(criteria, reach, survey):
    """Return the reach card, the "Who can answer" rows and the FR-11 schedule rows of W-03.

    Also the admin review page.
    """
    return {
        "reach": _reach_card(reach),
        "schedule": {
            "opens_on": survey.opens_on,
            "closes_on": survey.closes_on,
            "target_responses": survey.target_responses,
        },
        "who": {
            "gender": Gender(criteria["gender"]).label if criteria["gender"] else "",
            "age": _age_phrase(criteria["age_min"], criteria["age_max"]),
            "regions": _labels(Governorate, criteria["regions"]),
            "education_levels": _labels(Education, criteria["education_levels"]),
            "occupations": _labels(Occupation, criteria["occupations"]),
            "marital_statuses": _labels(MaritalStatus, criteria["marital_statuses"]),
            "interests": _labels(Interest, criteria["interests"]),
        },
    }


@require_POST
def close_survey(request, survey_id):
    """Handle close Survey status action through SurveyService."""
    response = _redirect_if_unauthenticated(request)
    if response:
        return response

    try:
        SurveyService().close_survey(request.user, survey_id)
    except SmartSurveyException as error:
        _show_service_error(request, error)
    else:
        messages.success(request, "Survey closed successfully.")
    return redirect("surveys:survey_list")


@require_POST
def pause_survey(request, survey_id):
    """Pause a published survey through SurveyService (FR-11)."""
    response = _redirect_if_unauthenticated(request)
    if response:
        return response

    try:
        SurveyService().pause_survey(request.user, survey_id)
    except SmartSurveyException as error:
        _show_service_error(request, error)
    else:
        messages.success(request, "Survey paused.")
    return redirect("surveys:survey_list")


@require_POST
def resume_survey(request, survey_id):
    """Resume a paused survey through SurveyService (FR-11)."""
    response = _redirect_if_unauthenticated(request)
    if response:
        return response

    try:
        SurveyService().resume_survey(request.user, survey_id)
    except SmartSurveyException as error:
        _show_service_error(request, error)
    else:
        messages.success(request, "Survey resumed.")
    return redirect("surveys:survey_list")


@require_POST
def copy_survey(request, survey_id):
    """Copy an owned survey into a new draft through SurveyService (FR-19)."""
    response = _redirect_if_unauthenticated(request)
    if response:
        return response

    try:
        survey = SurveyService().copy_survey(request.user, survey_id)
    except SmartSurveyException as error:
        _show_service_error(request, error)
        return redirect("surveys:survey_list")
    messages.success(
        request,
        "Survey copied. This is a new draft: check the questions, set the schedule and "
        "submit it for review.",
    )
    return redirect("surveys:manage_questions", survey.survey_id)


@require_http_methods(["GET"])
def survey_templates(request):
    """List the built-in templates a provider can start a draft from (FR-19)."""
    _, response = _load_provider_surveys_or_redirect(request)
    if response:
        return response

    return render(
        request,
        "surveys/survey_templates.html",
        {"templates": SurveyService.list_templates()},
    )


@require_POST
def use_template(request, key):
    """Create a new draft from a built-in template through SurveyService (FR-19)."""
    response = _redirect_if_unauthenticated(request)
    if response:
        return response

    try:
        survey = SurveyService().create_from_template(request.user, key)
    except SmartSurveyException as error:
        _show_service_error(request, error)
        return redirect("surveys:survey_list")
    messages.success(
        request,
        "Draft created from the template. Edit the questions, set the targeting and submit "
        "it for review.",
    )
    return redirect("surveys:manage_questions", survey.survey_id)


@require_http_methods(["GET"])
def share_survey(request, survey_id):
    """Show the invitation link, the copy button and the QR code of a survey (FR-10, W-10)."""
    invitation, response = _load_invitation_or_redirect(request, survey_id)
    if response:
        return response

    survey = invitation["survey"]
    context = {
        "survey_id": survey.survey_id,
        "survey_title": survey.title,
        "link": invitation["link"],
        "qr_data_uri": qr_data_uri(invitation["link"]),
        "is_published": survey.status == SurveyStatus.PUBLISHED,
    }
    return render(request, "surveys/share_survey.html", context)


@require_http_methods(["GET"])
def share_qr_svg(request, survey_id):
    """Download the QR code of a survey's invitation link as an SVG file (FR-10)."""
    invitation, response = _load_invitation_or_redirect(request, survey_id)
    if response:
        return response

    svg = HttpResponse(qr_svg_bytes(invitation["link"]), content_type="image/svg+xml")
    svg["Content-Disposition"] = (
        f'attachment; filename="survey-{survey_id}-invitation-qr.svg"'
    )
    return svg


def _load_invitation_or_redirect(request, survey_id):
    """Return the invitation from SurveyService, or a redirect to the log-in or the list."""
    response = _redirect_if_unauthenticated(request)
    if response:
        return None, response

    try:
        return SurveyService().get_invitation(request.user, survey_id), None
    except NotEditable as error:
        messages.info(request, str(error))
    except SmartSurveyException as error:
        _show_service_error(request, error)
    return None, redirect("surveys:survey_list")


# The four pages of a draft's setup, in order: (key, label, url name).
DRAFT_STEPS = (
    ("details", "Details", "surveys:edit_survey"),
    ("questions", "Questions", "surveys:manage_questions"),
    ("targeting", "Targeting", "surveys:targeting_criteria"),
    ("submit", "Submit", "surveys:submit_for_review"),
)


def _draft_steps(request, survey_id, current):
    """Return the step bar of a draft's setup pages: {"draft_steps", "draft_steps_hint"}.

    Each step is {"label", "url", "state"}; state is current, done, locked or todo. Submit
    is locked until the draft has a question and saved targeting. Without a survey (the
    create page) only Details is reachable.
    """
    if survey_id is None:
        return {
            "draft_steps": [
                {
                    "label": label,
                    "url": None,
                    "state": "current" if key == current else "todo",
                }
                for key, label, _ in DRAFT_STEPS
            ],
            "draft_steps_hint": False,
        }

    has_questions = bool(QuestionService().get_survey_question_rows(request.user, survey_id))
    has_targeting = bool(TargetingService().get_criteria_initial(request.user, survey_id))
    done = {"details": True, "questions": has_questions, "targeting": has_targeting}
    submit_locked = not (has_questions and has_targeting)

    steps = []
    for key, label, url_name in DRAFT_STEPS:
        url = reverse(url_name, args=[survey_id])
        if key == current:
            state = "current"
        elif done.get(key):
            state = "done"
        elif key == "submit" and submit_locked:
            state, url = "locked", None
        else:
            state = "todo"
        steps.append({"label": label, "url": url, "state": state})
    return {
        "draft_steps": steps,
        "draft_steps_hint": submit_locked and current != "submit",
    }


def _survey_settings(cleaned_data):
    """Return the order (FR-16), schedule and limit (FR-11) keyword arguments of SurveyForm."""
    return {
        name: cleaned_data[name]
        for name in (
            "shuffle_questions",
            "shuffle_options",
            "opens_on",
            "closes_on",
            "target_responses",
        )
    }


def _load_provider_surveys_or_redirect(request):
    """Load provider surveys through SurveyService or return a redirect response."""
    response = _redirect_if_unauthenticated(request)
    if response:
        return [], response

    try:
        surveys = list(SurveyService().list_provider_surveys(request.user))
    except SmartSurveyException as error:
        _show_service_error(request, error)
        return [], redirect("users:login")

    return surveys, None


def _load_provider_survey_items_or_redirect(request, status=None, query=""):
    """Load provider survey rows with action flags through SurveyService."""
    response = _redirect_if_unauthenticated(request)
    if response:
        return [], response

    try:
        survey_items = list(
            SurveyService().list_provider_survey_items(request.user, status=status, query=query)
        )
    except SmartSurveyException as error:
        _show_service_error(request, error)
        return [], redirect("users:login")

    return survey_items, None


def _redirect_if_unauthenticated(request):
    """Return a login redirect when the user is not authenticated."""
    if request.user.is_authenticated:
        return None

    messages.error(request, "Please log in to continue.", extra_tags="danger")
    return redirect("users:login")


def _find_survey(surveys, survey_id):
    """Find a survey in an already authorized provider survey list."""
    for survey in surveys:
        if survey.survey_id == survey_id:
            return survey
    return None


def _dashboard_metrics(surveys):
    """Build provider dashboard counts grouped by survey status."""
    return {
        "total": len(surveys),
        "draft": _status_count(surveys, SurveyStatus.DRAFT),
        "pending": _status_count(surveys, SurveyStatus.PENDING_REVIEW),
        "published": _status_count(surveys, SurveyStatus.PUBLISHED),
        "paused": _status_count(surveys, SurveyStatus.PAUSED),
        "closed": _status_count(surveys, SurveyStatus.CLOSED),
    }


def _status_count(surveys, status):
    """Count surveys matching a status."""
    return sum(1 for survey in surveys if survey.status == status)


RECENT_SURVEYS = 5
ATTENTION_LIMIT = 5
# A published survey whose closing date is today or within this many days needs attention.
CLOSING_SOON_DAYS = 2


def _needs_attention(rows):
    """Return drafts the admin returned, then published surveys closing soon; at most 5."""
    today = timezone.localdate()
    last_day = today + timedelta(days=CLOSING_SOON_DAYS)
    returned = [
        {"kind": "returned", "survey": row}
        for row in rows
        if row["status"] == SurveyStatus.DRAFT and row["rejection_reason"]
    ]
    closing_rows = [
        row
        for row in rows
        if row["status"] == SurveyStatus.PUBLISHED
        and row["closes_on"] is not None
        and today <= row["closes_on"] <= last_day
    ]
    closing = [
        {"kind": "closing", "survey": row}
        for row in sorted(closing_rows, key=lambda row: row["closes_on"])
    ]
    return (returned + closing)[:ATTENTION_LIMIT]


def _status_tabs(counts, status, query):
    """Return the status tabs of the survey list; each link keeps the title search."""
    tabs = []
    for value, label in [("ALL", "All"), *SurveyStatus.choices]:
        params = {}
        if value != "ALL":
            params["status"] = value
        if query:
            params["q"] = query
        tabs.append(
            {
                "label": label,
                "count": counts[value],
                "url": f"?{urlencode(params)}",
                "current": (status or "ALL") == value,
            }
        )
    return tabs


def _survey_row(survey):
    """Build a template-ready survey row."""
    return {
        "id": survey.survey_id,
        "title": survey.title,
        "description": survey.description,
        "status": survey.status,
        "status_label": survey.get_status_display(),
        "status_badge": _status_badge(survey.status),
        "created_at": survey.created_at,
        "published_at": survey.published_at,
        "closed_at": survey.closed_at,
        "can_edit": survey.can_edit(),
        "can_delete": survey.can_delete(),
        "is_pending_review": survey.is_pending_review(),
        # FR-12: the admin's reason stays on the draft until the next submit clears it.
        "rejection_reason": survey.rejection_reason,
        "reviewed_at": survey.reviewed_at,
        # FR-11: "Opens on" shows only while a published survey waits for its opening date.
        "opens_on": survey.opens_on,
        "opens_later": (
            survey.status == SurveyStatus.PUBLISHED
            and survey.opens_on is not None
            and survey.opens_on > timezone.localdate()
        ),
        "closes_on": survey.closes_on,
        "target_responses": survey.target_responses,
    }


def _survey_item_row(item):
    """Add service-provided action flags to a survey row."""
    row = _survey_row(item["survey"])
    row.update(
        {
            "can_edit": item["can_edit"],
            "can_delete": item["can_delete"],
            "can_submit": item["can_submit"],
            "is_pending_review": item["is_pending_review"],
            "can_close": item["can_close"],
            "can_pause": item["can_pause"],
            "can_resume": item["can_resume"],
            "can_manage_questions": item["can_manage_questions"],
            "can_manage_targeting": item["can_manage_targeting"],
            "can_view_analytics": item["can_view_analytics"],
            "can_share": item["can_share"],
            "response_count": item["response_count"],
            "open_url": _open_url(item),
        }
    )
    row.update(_ring(row["status"], item["response_count"], row["target_responses"]))
    return row


def _open_url(item):
    """Return where a survey's title leads: its analytics, its preview, or its questions."""
    survey_id = item["survey"].survey_id
    if item["can_view_analytics"]:
        return reverse("analysis:analytics_dashboard", args=[survey_id])
    if item["is_pending_review"]:
        return reverse("surveys:preview_survey", args=[survey_id])
    return reverse("surveys:manage_questions", args=[survey_id])


# The list ring is a circle of radius 20 in a 48 px box.
RING_CIRCUMFERENCE = 2 * math.pi * 20
RING_STATUSES = frozenset({SurveyStatus.PUBLISHED, SurveyStatus.PAUSED, SurveyStatus.CLOSED})


def _ring(status, count, target):
    """Return the response ring of a published, paused or closed survey; {} otherwise.

    With a target the arc is the share of it, capped at the full circle, and the text the
    percent; without one the arc is empty and the text the count.
    """
    if status not in RING_STATUSES:
        return {}
    if target:
        arc = RING_CIRCUMFERENCE * min(count / target, 1)
        return {
            "ring_text": f"{math.floor(count * 100 / target + 0.5)}%",
            "ring_dash": f"{arc:.2f} {RING_CIRCUMFERENCE:.2f}",
            "ring_reached": count >= target,
            "ring_label": f"{count} of {target} responses",
        }
    return {
        "ring_text": str(count),
        "ring_dash": f"{0:.2f} {RING_CIRCUMFERENCE:.2f}",
        "ring_reached": False,
        "ring_label": "1 response" if count == 1 else f"{count} responses",
    }


def _status_badge(status):
    """Return the Bootstrap badge class for a survey status."""
    return {
        SurveyStatus.DRAFT: "text-bg-secondary",
        SurveyStatus.PENDING_REVIEW: "text-bg-warning",
        SurveyStatus.PUBLISHED: "text-bg-success",
        SurveyStatus.PAUSED: "text-bg-info",
        SurveyStatus.CLOSED: "text-bg-dark",
    }.get(status, "text-bg-secondary")


def _blank_to_none(value):
    """Normalize blank form values for service-layer criteria handling."""
    if value in {"", None}:
        return None
    return value


def _criteria_kwargs(values):
    """Return TargetingService criteria keyword arguments from form data or saved values."""
    return {
        "gender": _blank_to_none(values.get("gender")),
        "age_min": values.get("age_min"),
        "age_max": values.get("age_max"),
        **{name: values.get(name) or [] for name, _, _ in TargetingService.LIST_CHOICES},
    }


# The age phrases of summaries; the targeting page hands the same formats to site.js.
AGE_PHRASES = {
    "both": "{min} to {max}",
    "min": "{min} or older",
    "max": "{max} or younger",
}


def _age_phrase(age_min, age_max):
    """Return "18 to 34", "18 or older", "34 or younger", or "" when both ages are empty."""
    has_min = age_min not in {None, ""}
    has_max = age_max not in {None, ""}
    if has_min and has_max:
        key = "both"
    elif has_min:
        key = "min"
    elif has_max:
        key = "max"
    else:
        return ""
    return AGE_PHRASES[key].format(min=age_min, max=age_max)


def _who_summary(gender, age_min, age_max):
    """Return the Who summary ("Female, 18 to 34"); "" means no restriction (shown as Any)."""
    parts = []
    if gender in {Gender.MALE, Gender.FEMALE}:
        parts.append(Gender(gender).label)
    phrase = _age_phrase(age_min, age_max)
    if phrase:
        parts.append(phrase)
    return ", ".join(parts)


def _labels(enum, values):
    """Return the enum labels of stored codes, in their stored order."""
    return [enum(value).label for value in values]


def _reach_card(reach):
    """Return reach values for the templates: count, total and percent only where shown.

    A hidden block never prints a number the visible state does not show (P-19).
    """
    shows_count = reach["state"] in {"everyone", "narrowed"}
    return {
        "state": reach["state"],
        "count": reach["count"] if shows_count else "",
        "total": reach["total"] if shows_count else "",
        "percent": (reach["percent"] or 0) if shows_count else 0,
    }


def _json_error(error):
    """Return (status, code) for a service error, from the API's shared mapping."""
    for exception_class, status_and_code in CORE_ERRORS.items():
        if isinstance(error, exception_class):
            return status_and_code
    return 500, "internal_error"


def _show_service_error(request, error):
    """Display a service-layer exception as a Django message."""
    messages.error(request, str(error), extra_tags="danger")
