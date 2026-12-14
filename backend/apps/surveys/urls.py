from django.urls import path

from . import views

app_name = "surveys"

urlpatterns = [
    path("provider/dashboard/", views.provider_dashboard, name="provider_dashboard"),
    path("", views.survey_list, name="survey_list"),
    path("create/", views.create_survey, name="create_survey"),
    path("templates/", views.survey_templates, name="survey_templates"),
    path("templates/<slug:key>/use/", views.use_template, name="use_template"),
    path("<int:survey_id>/copy/", views.copy_survey, name="copy_survey"),
    path("<int:survey_id>/edit/", views.edit_survey, name="edit_survey"),
    path(
        "<int:survey_id>/questions/",
        views.manage_questions,
        name="manage_questions",
    ),
    path(
        "<int:survey_id>/questions/<int:question_id>/delete/",
        views.delete_question,
        name="delete_question",
    ),
    path(
        "<int:survey_id>/questions/<int:question_id>/move/",
        views.move_question,
        name="move_question",
    ),
    path("<int:survey_id>/preview/", views.preview_survey, name="preview_survey"),
    path(
        "<int:survey_id>/targeting/",
        views.targeting_criteria,
        name="targeting_criteria",
    ),
    path(
        "<int:survey_id>/targeting/reach/",
        views.targeting_reach,
        name="targeting_reach",
    ),
    path("<int:survey_id>/delete/", views.delete_survey, name="delete_survey"),
    path("<int:survey_id>/submit/", views.submit_for_review, name="submit_for_review"),
    path("<int:survey_id>/close/", views.close_survey, name="close_survey"),
    path("<int:survey_id>/pause/", views.pause_survey, name="pause_survey"),
    path("<int:survey_id>/resume/", views.resume_survey, name="resume_survey"),
    path("<int:survey_id>/share/", views.share_survey, name="share_survey"),
    path("<int:survey_id>/share/qr.svg", views.share_qr_svg, name="share_qr_svg"),
]
