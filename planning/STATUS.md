# STATUS — 2026-12-02
Branch: fix/web-check-1
Task: TASK-80 — website fixes from the check after TASK-79 (static cache, table width, wrong-role redirect)
Done: runserver serves static files through WhiteNoise (Cache-Control: max-age=0); .table-responsive positioned;
  a signed-in user of the wrong role goes to the home page with one message (analysis, surveys loaders, admin panel).
Changes: 10 modified, 1 new, 0 deleted — config/settings.py, static/css/site.css, apps/analysis/*views.py, tests/views/test_web_check_fixes.py
Tests: 97 passed (changed and affected view test files); full backend suite 2025 passed (baseline 2016); full suites run in CI
Check: OK (System check identified no issues); makemigrations --check: No changes detected
Committed: yes (start 32264fd; fix commit on this branch)
Open questions: the CSV export refusal says "Only service providers can view survey analytics." (QualityService), not the survey message
Next: review and merge the TASK-80 PR into develop
