# STATUS — 2026-12-22
Branch: fix/app-offline-fonts
Task: TASK-90 — the respondent app runs with no network (bundled fonts, local CanvasKit; D-445, D-446, D-449)
Done: ReadexPro, IBMPlexSans, Roboto (SDK, Apache 2.0) and IBMPlexSansArabic declared under flutter: fonts:, loaded
  before main(); google_fonts removed (pubspec.lock: only google_fonts gone); SsType plain TextStyles with the Arabic
  fallback; run command in both READMEs. With google_fonts, 3 of 5 earlier blocked starts drew headings in Roboto.
  Headless Chrome 1280x800, gstatic blocked: 10 of 10 loads visible, 0 page gstatic requests, 0 px vs develop online.
Changes: 6 modified, 13 new, 0 deleted — frontend/assets/google_fonts/, frontend/assets/fonts/roboto/,
  frontend/pubspec.yaml + pubspec.lock, frontend/lib/theme/app_theme.dart, README.md + frontend/README.md
Tests: flutter analyze no issues; flutter test --no-pub 338 passed (178 + 160 shards); full suites run in CI
Check: OK (System check identified no issues)
Committed: yes (0cbbe65, 1e29ca6, ed6620f, f984897 + this status commit); not pushed
Open questions: real offline run by the user (network off) still to do before push
Next: user runs the real offline test; then push, ls-remote, and gh pr create with %TEMP%\pr-90.md
