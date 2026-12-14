"""Template context shared by every page (TASK-76)."""

# The sidebar section of each named page; every other surveys: and analysis: page is "surveys".
NAV_SECTIONS = {
    "surveys:provider_dashboard": "overview",
    "admin_panel:admin_dashboard": "overview",
    "surveys:survey_templates": "templates",
    "admin_panel:review_queue": "review",
    "admin_panel:review_survey": "review",
    "admin_panel:user_management": "users",
    "admin_panel:system_reports": "reports",
}
SURVEY_NAMESPACES = ("surveys", "analysis")


def nav_section(request):
    """Return the sidebar section of the current page, or "" when none applies."""
    match = getattr(request, "resolver_match", None)
    if match is None:
        return {"nav_section": ""}

    view_name = match.view_name
    if view_name in NAV_SECTIONS:
        return {"nav_section": NAV_SECTIONS[view_name]}
    if match.namespace in SURVEY_NAMESPACES:
        return {"nav_section": "surveys"}
    return {"nav_section": ""}
