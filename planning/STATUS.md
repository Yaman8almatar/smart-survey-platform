# STATUS — 2026-12-22
Branch: fix/app-offline-fonts
Task: TASK-90 — the respondent app runs with no network (bundled fonts, local CanvasKit; D-445, D-446, D-449)
Done: design TTFs (google_fonts 8.2.1 pinned hashes), Roboto (SDK, Apache 2.0) and IBM Plex Sans Arabic bundled;
  allowRuntimeFetching = false; Arabic fallback on SsType heading/body/label/caption; run command in both READMEs.
  gstatic blocked in the test Chrome: 0 gstatic requests over log in, list, survey, Profile; 5 fresh starts all OK.
Changes: 5 modified, 14 new, 0 deleted — frontend/assets/google_fonts/, frontend/assets/fonts/roboto/,
  frontend/pubspec.yaml, frontend/lib/main.dart + lib/theme/app_theme.dart, README.md + frontend/README.md
Tests: flutter analyze no issues; flutter test --no-pub 338 passed (337 + 1 new); theme + app start 8 passed; full suites run in CI
Check: OK (System check identified no issues)
Committed: yes (fonts 0cbbe65; code 1e29ca6 + this README/status commit); not pushed
Open questions: real offline run by the user (network off) still to do before push
Next: user runs the real offline test; then push, ls-remote, and gh pr create with %TEMP%\pr-90.md
