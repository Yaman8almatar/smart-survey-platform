# STATUS — 2026-12-20
Branch: test/app-bar-semantics
Task: TASK-87 — guard the bottom bar's selected state for screen readers (test only, D-418); PR to develop opened by the user
Done: D-407 (4) was a false finding: NavigationBar's own MergeSemantics sets selected on each destination, outside our
  _Destination, so excludeSemantics does not drop it; home_shell.dart is unchanged.
  Test (i) in home_shell_test.dart checks that Surveys, then Profile after a tap, is announced as selected.
Changes: 2 modified, 0 new, 0 deleted — frontend/test/features/home/home_shell_test.dart, planning/STATUS.md
Tests: flutter test 337 passed (baseline 336 + 1); flutter analyze no issues; full suites run in CI
Check: OK (System check identified no issues)
Committed: yes (start d8ba7e4; test f388854, a914f5c + this status commit)
Open questions: checked in widget tests only, not with TalkBack on a device
Next: user opens the PR with the printed gh pr create command; Hasan approves; merge into develop
