# STATUS — 2026-12-23
Branch: fix/app-offline-fonts
Task: TASK-90 — the respondent app runs with no network (bundled fonts, local CanvasKit; D-445, D-446, D-449)
Done: all fonts (ReadexPro, IBMPlexSans, Roboto, IBMPlexSansArabic) declared under flutter: fonts:; google_fonts
  removed; SsType plain TextStyles with the Arabic fallback; run command in both READMEs. Headless, gstatic blocked:
  10 of 10 loads 0 px vs develop, 0 page gstatic requests. Real offline test (airplane mode) passed, 2 starts.
Changes: 6 modified, 13 new, 0 deleted — frontend/assets/google_fonts/, frontend/assets/fonts/roboto/,
  frontend/pubspec.yaml + pubspec.lock, frontend/lib/theme/app_theme.dart, README.md + frontend/README.md
Tests: test/theme/ 5 passed; earlier flutter analyze no issues, flutter test --no-pub 338 passed; full suites run in CI
Check: OK (System check identified no issues)
Committed: yes (0cbbe65, 1e29ca6, ed6620f, f984897, 58872d7 + this status commit); pushed to origin
Open questions: none
Next: user opens the PR with gh pr create --body-file %TEMP%\pr-90.md; board: move TASK-90 to Review
