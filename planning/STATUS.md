# STATUS — 2026-12-02
Branch: feat/builder-steps-analytics-tabs
Task: TASK-78 — draft step bar on the four setup pages, analytics tabs, caption in Syria time
Done: Details/Questions/Targeting/Submit bar on create, edit, questions, targeting and submit pages; Save and continue on details and targeting;
      analytics in Overview, Quality, Sentiment, Questions tabs with one group/filter form and a Responses tab (also on the response list); "by day (Syria time)".
Changes: 17 modified, 4 new, 0 deleted — backend/apps/surveys/views.py, backend/apps/surveys/templates/surveys/_draft_steps.html, backend/apps/analysis/templates/analysis/_analytics_tabs.html, backend/apps/analysis/templates/analysis/analytics_dashboard.html, backend/static/js/site.js
Tests: backend whole suite 2006 passed (baseline 1988, +18 new); changed view test files 117 passed; full suites run in CI
Check: OK (makemigrations --check: No changes detected)
Committed: yes (TASK-78 commit on this branch)
Open questions: none
Next: review and merge the TASK-78 PR into develop
