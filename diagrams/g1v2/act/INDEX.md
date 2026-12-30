# Activity diagrams (UML 2.5.1 Clause 15; DIAGRAM-STANDARD-G1 A1 to A4)

Drawn 15 Dec 2026 from develop d55591f (batch B8), except uc04-activity-answer (batch 1, b4510da). Every
decision diamond is empty and carries its question in the guards of its flows (A2); every check the server
makes is a decision of its own (A3); loops use repeat ... repeat while with a guard on each flow (A4). Lanes:
the actor, the client (App, Website, or "App or website" where the flow moves from the app to a page the
email opens) and the server. Rendered with PlantUML 1.2025.8 and head.iuml (300 dpi, Liberation Sans 11).

| File | Caption in the report | Code read |
|---|---|---|
| uc01-activity-register | UC-01 (1 of 3) Register and confirm the email | auth/register_screen.dart; api/views.py RegisterView; AuthenticationService.register_respondent; AccountEmailService.send_confirmation, confirm_email, resend_confirmation; users/views.py confirm_email, resend_confirmation |
| uc01-activity-login | UC-01 (2 of 3) Log in in the app | auth/login_screen.dart _submit, _failWith; api/views.py TokenView; AuthenticationService.authenticate_user; settings API_ACCESS_TOKEN_LIFETIME, API_REFRESH_TOKEN_LIFETIME; home/home_shell.dart |
| uc01-activity-recover | UC-01 (3 of 3) Recover the password | auth/login_screen.dart _copyResetLink; users/views.py password_reset, password_reset_confirm; AccountEmailService.send_password_reset, check_password_reset_link, reset_password |
| uc04-activity-open | UC-04 (1 of 3) Open the survey and resume | answer/survey_start_screen.dart _load, _start, _continue, _startOver; answer_models.dart keptFor; api/views.py SurveyDetailView, DraftView; ResponseService.ensure_can_answer, get_draft, delete_draft |
| uc04-activity-answer | UC-04 (2 of 3) Answer and send | batch 1 (D-388 (4)) |
| uc04-activity-invite | UC-04 (3 of 3) Entry by invitation link (FR-10) | main.dart; invitations/invitation_repository.dart capture, resolve; invitations/invitation_flow.dart run; surveys/eligible_surveys_screen.dart _runInvitation; api/views.py InvitationView; SurveyService.resolve_invitation |
| uc05-activity-notifications | UC-05 View notifications (FR-20) | home/home_shell.dart _unseen; notifications/notifications_screen.dart _markSeen; notifications/notification_rules.dart notificationsFor (0 to 2 days, 0 to 7 days); api/views.py EligibleSurveysView |
| uc10-activity-targeting | UC-10 Define targeting and preview reach | surveys/views.py targeting_criteria, targeting_reach; TargetingService.reach, describe_reach, save_criteria; disclosure.band; static/js/site.js DELAY_MS 400 |
| uc11-activity-submit | UC-11 (1 of 2) Submit the survey for review | surveys/views.py submit_for_review; SurveyService.get_publish_preview, submit_for_review, _get_publishable_survey |
| uc11-activity-lifecycle | UC-11 (2 of 2) Pause, resume and close | surveys/_survey_actions_menu.html; surveys/views.py pause_survey, resume_survey, close_survey; SurveyService.pause_survey, resume_survey, close_survey; SurveyRepository.close_past_end |
| uc14-activity-review | UC-14 Review survey (approve or reject) | admin_panel/views.py review_survey, approve_survey, reject_survey; SurveyReviewService.get_review, approve, reject, _ensure_pending |
| fr04-activity-flags | FR-04 quality rules (1 of 2) Evidence to flags | services/quality_rules.py evaluate, _verdict, _speeding (rule a: half of 3 or more timed closed answers under 2 s; rule b: mean speed factor 2 or more, medians from 20 trusted responses) |
| fr04-activity-score | FR-04 quality rules (2 of 2) Score, band and the provider's decision | quality_rules.score, band; QualityService.evaluate_survey, set_response_inclusion, exclude_flagged, include_all, _apply_inclusion; analysis/views.py exclude_flagged, include_all; disclosure.results_open |
| worker-activity | T-9 and FR-05 analysis worker | management/commands/run_analysis_worker.py; AnalysisService.queue_open_text_answers, process_pending_batch, _analyse_claimed_result; AnalysisRepository.claim_batch; services/text_language.py |

Simplifications, each said in the use case text instead: the respondent leaving and coming back (A4); a
network error that keeps the invitation token; a second admin deciding on the same survey (the lock refuses
it with "This survey is no longer waiting for review."); the reason checks of FR-04 shown as rules a and b.
