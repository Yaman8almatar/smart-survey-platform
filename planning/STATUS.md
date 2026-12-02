# STATUS — 2026-12-02
Branch: feat/web-polish
Task: TASK-79 — website polish: one analytics tab group, IBM Plex Sans Arabic, no repeated back links, one confirm dialog
Done: Responses inside the analytics tab group; IBM Plex Sans Arabic 400/500/600 vendored from @fontsource 5.3.0 (hashes match);
      back links removed on analytics, responses, questions, share, templates; Bootstrap confirm dialog (providers only, D-356) for deleting a question or a survey.
Changes: 17 modified, 4 new, 0 deleted — backend/templates/base.html, backend/static/js/site.js, backend/static/css/site.css, backend/static/vendor/fonts/fonts.css, backend/tests/views/test_web_polish.py
Tests: backend whole suite 2016 passed (baseline 2006, +10 new); changed view test files 99 passed; full suites run in CI
Check: OK (makemigrations --check: No changes detected)
Committed: yes (TASK-79 commit on this branch)
Open questions: browser check as the demo provider (tab groups, Arabic answers, both dialogs) not done — demo sign-in not available to the session
Next: review and merge the TASK-79 PR into develop
