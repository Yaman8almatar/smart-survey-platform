# STATUS — 2026-12-14
Branch: feat/app-bottom-nav
Task: TASK-86 — a bottom navigation bar in the respondent app (Surveys, Answered, Notifications, Profile); PR to develop opened by the user
Done: HomeShell (features/home/home_shell.dart) with a Material 3 NavigationBar, lazy IndexedStack tabs (Surveys and Profile kept,
  Answered and Notifications fresh each visit), badge on Notifications, Log out in the Profile tab app bar, back selects Surveys,
  Back to surveys ends on the Surveys tab; the list app bar has no bell and no Account menu (B1-B10).
Changes: 15 modified, 2 new, 0 deleted (lib 8 + 1 new, test 6 + 1 new, STATUS) — frontend/lib/features/home/home_shell.dart, frontend/lib/features/surveys/eligible_surveys_screen.dart, frontend/lib/theme/app_theme.dart, frontend/test/features/home/home_shell_test.dart, planning/STATUS.md
Tests: flutter test 336 passed (baseline 328 + 8 shell tests); flutter analyze no issues; strings check STRINGS AS EXPECTED; full suites run in CI
Check: OK (System check identified no issues)
Committed: yes (start b786fa4; shell b84f881, fixes 6ed2e2c and 4325c6e, tests 1380e29 + this status commit)
Open questions: widget_test.dart and login_screen_test.dart each changed one assert (user-approved): find.text('Surveys') now
  matches the app bar title and the bar label; KANBAN card not moved (outside write scope)
Next: user opens the PR with the printed gh pr create command; Hasan or Yousef approves; merge into develop
TASK-81 (2026-12-16, docs/diagrams-v2-b8): diagram batch B8 into diagrams/g1v2 (13 activity, Chen ERD, 2 state machines, Figure 2.1); SUMS OK 259, ALL PASS 116, RULES PASS 88, ACTIVATIONS PASS 88; PR by the user
