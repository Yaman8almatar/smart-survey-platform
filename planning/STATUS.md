# STATUS — 2026-12-14
Branch: feat/app-motion
Task: TASK-85 — the respondent app answers every action with motion (M1-M7); PR to develop opened by the user
Done: M1 shared-axis page transition, M2 card-to-start-screen container transform, M3 card skeletons and state/result
  cross-fades, M4 badge pop, M5 selection haptic, M6 sent check scale-in with one ping and success haptic, M7 splash;
  all skipped under reduced motion; animations 2.1.1 (offline, pub.dev archives unreachable); strings unchanged.
Changes: 13 modified, 4 new, 0 deleted — frontend/lib/features/surveys/, frontend/lib/widgets/ (card_skeleton, state_cross_fade, haptics), frontend/lib/theme/app_theme.dart, frontend/test/widgets/motion_test.dart, planning/STATUS.md
Tests: flutter test 328 passed (baseline 324 + 4 motion tests); flutter analyze no issues; full suites run in CI
Check: OK (System check identified no issues)
Committed: yes (start b44ea39; last 438d7e2 + this status commit)
Open questions: animations pinned ^2.1.1 (latest 3.0.0) because this network cannot download package archives;
  KANBAN card not moved (outside write scope)
Next: user opens the PR with the printed gh pr create command; review and merge into develop
