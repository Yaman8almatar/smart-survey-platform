# STATUS — 2026-12-02
Branch: feat/web-shell-survey-list
Task: TASK-76 — website redesign, part 1 (role sidebar, one actions menu per survey, overview pages)
Done: Brand-deep sidebar for providers and admins (nav_section context processor); survey list as rows with a response ring,
      status tabs, title search and one actions menu; provider and admin overviews with linked figures and attention lists.
Changes: 14 modified, 10 new, 0 deleted — backend/templates/base.html, backend/apps/surveys/views.py, backend/services/survey_service.py, backend/apps/admin_panel/views.py, backend/static/css/site.css
Tests: whole suite 1984 passed locally (1924 before; 60 new, 3 changed); full suites run in CI
Check: System check identified no issues (0 silenced); makemigrations: No changes detected
Committed: yes (f2fc86f feat commit, then a fix commit moving the sidebar into base.html)
Open questions: none
Next: Review and merge the PR into develop; TASK-77 (builder step bar, analytics tabs).
