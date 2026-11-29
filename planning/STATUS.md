# STATUS — 2026-11-29
Branch: feat/fr10-invitation-app
Task: TASK-66 — FR-10 Part B: the respondent app opens an invitation link (Refs #24)
Done: invite token captured from ?invite= in main and kept in secure storage; log-in and profile banners;
  the list runs the flow (server resolve, profile completion, survey check, start screen or one A-10 message).
Changes: 7 modified, 7 new, 0 deleted — frontend/lib/features/invitations/, frontend/lib/core/invite_store.dart,
  frontend/lib/features/surveys/eligible_surveys_screen.dart, frontend/lib/main.dart, frontend/test/features/invitations/
Tests: flutter test 266 passed (240 before, 26 new in test/features/invitations/); flutter analyze no issues; full suites run in CI
Check: skipped (the TASK-66 brief does not allow manage.py or any backend command)
Committed: yes, in the TASK-66 change commit
Open questions: none
Next: advisor reviews the PR; merge after PR #111 (server side) and the Monday 30 Nov review
