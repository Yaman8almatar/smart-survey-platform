# STATUS — 2026-12-02
Branch: fix/app-review-and-server-day
Task: TASK-77 — app review fixes, server day (Asia/Damascus) and answer order
Done: account menu with log-out confirmation, no constant match badge, Closes today/tomorrow, rating hint, two-line review header, reset link copied;
      TIME_ZONE Asia/Damascus + timezone.localdate() on the reports page; survey answers ordered by send time; D-346 and D-347 test updates.
Changes: 15 modified, 4 new, 0 deleted — backend/config/settings.py, backend/repositories/response_repository.py, frontend/lib/features/surveys/eligible_surveys_screen.dart, frontend/lib/features/answer/survey_answer_screen.dart, frontend/lib/features/auth/login_screen.dart
Tests: backend whole suite 1988 passed; flutter test 322 passed; flutter analyze no issues; full suites run in CI
Check: OK (makemigrations --check: No changes detected)
Committed: yes (TASK-77 commit on this branch)
Open questions: none
Next: review and merge the TASK-77 PR into develop
