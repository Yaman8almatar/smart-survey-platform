from django.contrib import messages
from django.contrib.auth import login as django_login
from django.contrib.auth import logout as django_logout
from django.shortcuts import redirect, render
from django.urls import NoReverseMatch, reverse
from django.views.decorators.http import require_GET, require_POST
from rest_framework.throttling import SimpleRateThrottle

from core.enums import USER_TYPE_LABELS, UserType
from core.exceptions import EmailNotConfirmed, SmartSurveyException
from services.account_email_service import AccountEmailService
from services.authentication_service import AuthenticationService

from .forms import (
    EmailRequestForm,
    LoginForm,
    NewPasswordForm,
    RespondentRegistrationForm,
    ServiceProviderRegistrationForm,
)

TOO_MANY_LOGIN_ATTEMPTS = "Too many log-in attempts. Wait a minute and try again."


class WebLoginThrottle(SimpleRateThrottle):
    """The API log-in rate, counted apart for the website and per client address only."""

    scope = "auth_token"

    def get_cache_key(self, request, view):
        # REMOTE_ADDR, not get_ident(): X-Forwarded-For is set by the client.
        return self.cache_format % {
            "scope": "web_login",
            "ident": request.META.get("REMOTE_ADDR", ""),
        }


def home_redirect(request):
    """Render the public or role-specific home page after Authentication flow state."""
    if not request.user.is_authenticated:
        return render(
            request,
            "users/home.html",
            {"public_actions": _public_home_actions()},
        )

    user = request.user
    context = {
        "is_personal_home": True,
        "user_name": getattr(user, "name", "") or user.email,
        "user_email": user.email,
        "role_label": USER_TYPE_LABELS[user.user_type],
        "account_status_label": user.get_account_status_display(),
        "role_badge_class": _role_badge_class(user.user_type),
        "status_badge_class": _status_badge_class(user.account_status),
        "welcome_message": _welcome_message_for(user.user_type),
        "quick_actions": _quick_actions_for(user.user_type),
    }
    return render(request, "users/home.html", context)


def register_service_provider(request):
    """Render provider registration and delegate account creation to AuthenticationService."""
    if request.method == "POST":
        form = ServiceProviderRegistrationForm(request.POST)
        if form.is_valid():
            try:
                user = AuthenticationService().register_service_provider(
                    form.cleaned_data["name"],
                    form.cleaned_data["email"],
                    form.cleaned_data["password"],
                )
            except SmartSurveyException as error:
                messages.error(request, str(error), extra_tags="danger")
            else:
                return _confirmation_sent(request, user)
    else:
        form = ServiceProviderRegistrationForm()

    return render(request, "users/register_service_provider.html", {"form": form})


def register_respondent(request):
    """Render respondent registration and delegate profile creation to AuthenticationService."""
    if request.method == "POST":
        form = RespondentRegistrationForm(request.POST)
        if form.is_valid():
            try:
                user = AuthenticationService().register_respondent(
                    form.cleaned_data["name"],
                    form.cleaned_data["email"],
                    form.cleaned_data["password"],
                    form.cleaned_data["age"],
                    form.cleaned_data["gender"],
                    form.cleaned_data["region"],
                    form.cleaned_data["interests"],
                )
            except SmartSurveyException as error:
                messages.error(request, str(error), extra_tags="danger")
            else:
                return _confirmation_sent(request, user)
    else:
        form = RespondentRegistrationForm()

    return render(request, "users/register_respondent.html", {"form": form})


def _confirmation_sent(request, user):
    """Email the confirmation link after a registration, then send the user to log-in."""
    AccountEmailService().send_confirmation(user, request.build_absolute_uri("/"))
    messages.success(
        request,
        f"Account created. We sent a confirmation link to {user.email}. Open it, then log in.",
    )
    return redirect("users:login")


def login_view(request):
    """Render login and delegate credential validation to AuthenticationService."""
    email_not_confirmed = None
    if request.method == "POST":
        form = LoginForm(request.POST)
        if not WebLoginThrottle().allow_request(request, None):
            messages.error(request, TOO_MANY_LOGIN_ATTEMPTS, extra_tags="danger")
            return render(request, "users/login.html", {"form": form}, status=429)
        if form.is_valid():
            try:
                user = AuthenticationService().authenticate_user(
                    form.cleaned_data["email"],
                    form.cleaned_data["password"],
                )
            except EmailNotConfirmed as error:
                # Shown in the form, with the link to send the confirmation again.
                email_not_confirmed = str(error)
            except SmartSurveyException as error:
                messages.error(request, str(error), extra_tags="danger")
            else:
                django_login(request, user)
                messages.success(request, "Logged in successfully.")
                return redirect(_dashboard_url_for(user))
    else:
        form = LoginForm()

    return render(
        request,
        "users/login.html",
        {"form": form, "email_not_confirmed": email_not_confirmed},
    )


@require_GET
def confirm_email(request, uidb64, token):
    """Open the emailed confirmation link."""
    try:
        AccountEmailService().confirm_email(uidb64, token)
    except SmartSurveyException as error:
        messages.error(request, str(error), extra_tags="danger")
        return redirect("users:resend_confirmation")
    messages.success(request, "Email confirmed. You can now log in.")
    return redirect("users:login")


def resend_confirmation(request):
    """Ask for a new confirmation link; the answer is the same for every address."""
    form = EmailRequestForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        AccountEmailService().resend_confirmation(
            form.cleaned_data["email"], request.build_absolute_uri("/")
        )
        messages.success(
            request,
            "If an unconfirmed account uses this email, we sent a new link. Check your inbox.",
        )
        return redirect("users:login")
    return render(request, "users/resend_confirmation.html", {"form": form})


def password_reset(request):
    """Ask for a password reset link; the answer is the same for every address."""
    form = EmailRequestForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        AccountEmailService().send_password_reset(
            form.cleaned_data["email"], request.build_absolute_uri("/")
        )
        messages.success(
            request,
            "If an account uses this email, we sent a link to reset its password. "
            "Check your inbox.",
        )
        return redirect("users:login")
    return render(request, "users/password_reset.html", {"form": form})


def password_reset_confirm(request, uidb64, token):
    """Choose a new password through the emailed link."""
    service = AccountEmailService()
    try:
        service.check_password_reset_link(uidb64, token)
    except SmartSurveyException as error:
        messages.error(request, str(error), extra_tags="danger")
        return redirect("users:password_reset")

    form = NewPasswordForm(request.POST if request.method == "POST" else None)
    error_message = None
    if request.method == "POST" and form.is_valid():
        try:
            service.reset_password(
                uidb64,
                token,
                form.cleaned_data["new_password1"],
                form.cleaned_data["new_password2"],
            )
        except SmartSurveyException as error:
            error_message = str(error)
        else:
            messages.success(request, "Your password has been changed. You can now log in.")
            return redirect("users:login")
    return render(
        request,
        "users/password_reset_confirm.html",
        {"form": form, "error_message": error_message},
    )


@require_POST
def logout_view(request):
    """End the active Django session; only a CSRF-protected POST may log out."""
    django_logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect("users:login")


def _dashboard_url_for(user):
    """Return the dashboard URL for the authenticated user's role."""
    route_names = {
        UserType.SERVICE_PROVIDER: ["surveys:provider_dashboard"],
        UserType.RESPONDENT: ["responses:use_app"],
        UserType.ADMIN: ["admin_panel:admin_dashboard"],
    }.get(user.user_type, [])

    for route_name in route_names:
        try:
            return reverse(route_name)
        except NoReverseMatch:
            continue

    return "/"


def _public_home_actions():
    """Build public home actions for unauthenticated visitors."""
    return _resolve_actions(
        [
            {
                "title": "Login",
                "description": "Access your account and continue your workflow.",
                "url_name": "users:login",
                "icon": "bi-box-arrow-in-right",
                "button_class": "btn-primary",
            },
            {
                "title": "Register Service Provider",
                "description": "Create surveys, manage questions, and review analytics.",
                "url_name": "users:register_service_provider",
                "icon": "bi-briefcase",
                "button_class": "btn-outline-primary",
            },
            {
                "title": "Register Respondent",
                "description": "Build your profile and participate in eligible surveys.",
                "url_name": "users:register_respondent",
                "icon": "bi-person-plus",
                "button_class": "btn-outline-secondary",
            },
        ]
    )


def _quick_actions_for(user_type):
    """Build role-specific quick actions for the home page."""
    actions_by_role = {
        UserType.SERVICE_PROVIDER: [
            {
                "title": "Provider Dashboard",
                "description": "Review provider activity and survey progress.",
                "url_name": "surveys:provider_dashboard",
                "icon": "bi-speedometer2",
            },
            {
                "title": "My Surveys",
                "description": "Open your survey list and manage current work.",
                "url_name": "surveys:survey_list",
                "icon": "bi-list-check",
            },
            {
                "title": "Create Survey",
                "description": "Start a new draft survey for your audience.",
                "url_name": "surveys:create_survey",
                "icon": "bi-plus-circle",
            },
        ],
        UserType.RESPONDENT: [
            {
                "title": "Answer surveys in the app",
                "description": "Answer surveys and keep your profile in the Smart Survey app.",
                "url_name": "responses:use_app",
                "icon": "bi-phone",
            },
        ],
        UserType.ADMIN: [
            {
                "title": "Admin Dashboard",
                "description": "Monitor platform administration at a glance.",
                "url_name": "admin_panel:admin_dashboard",
                "icon": "bi-speedometer2",
            },
            {
                "title": "User Management",
                "description": "Review and manage user account status.",
                "url_name": "admin_panel:user_management",
                "icon": "bi-people",
            },
            {
                "title": "System Reports",
                "description": "Open usage and activity reports.",
                "url_name": "admin_panel:system_reports",
                "icon": "bi-clipboard-data",
            },
        ],
    }
    return _resolve_actions(actions_by_role.get(user_type, []))


def _welcome_message_for(user_type):
    """Return the role-specific welcome message."""
    messages_by_role = {
        UserType.SERVICE_PROVIDER: "Manage surveys, questions, targeting criteria, and analytics.",
        UserType.RESPONDENT: (
            "Answer surveys and keep your profile in the Smart Survey app."
        ),
        UserType.ADMIN: "Manage users and monitor system activity.",
    }
    return messages_by_role.get(user_type, "Use the navigation to continue.")


def _role_badge_class(user_type):
    """Return the Bootstrap badge class for a user role."""
    return {
        UserType.SERVICE_PROVIDER: "text-bg-primary",
        UserType.RESPONDENT: "text-bg-success",
        UserType.ADMIN: "text-bg-dark",
    }.get(user_type, "text-bg-secondary")


def _status_badge_class(account_status):
    """Return the Bootstrap badge class for an account status."""
    return {
        "ACTIVE": "text-bg-success",
        "SUSPENDED": "text-bg-warning",
        "DELETED": "text-bg-secondary",
    }.get(account_status, "text-bg-secondary")


def _resolve_actions(action_definitions):
    """Resolve URL names into displayable action links."""
    actions = []
    for action in action_definitions:
        try:
            url = reverse(action["url_name"])
        except NoReverseMatch:
            continue

        actions.append({**action, "url": url})

    return actions
