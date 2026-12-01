# STATUS — 2026-12-01
Branch: feat/web-review-fixes-1
Task: TASK-75 — website review, batch 1 (admin user search, Arabic direction, Western digits, question builder)
Done: Admin search/filter/pagination with filter-keeping redirect (FR-15); bidi CSS + dir="auto"; Chart.js en-US locale and digits-only number fields;
      questions numbered 1..n, new question appended, options box by type, "Next: targeting".
Changes: 11 modified, 4 new, 0 deleted — backend/apps/admin_panel/views.py, backend/services/admin_service.py, backend/repositories/user_repository.py, backend/apps/surveys/views.py, backend/static/js/site.js
Tests: 112 passed (changed and related test files); whole suite 1924 passed locally; full suites run in CI
Check: System check identified no issues (0 silenced); makemigrations: No changes detected
Committed: yes (feat commit on feat/web-review-fixes-1)
Open questions: none
Next: Review and merge the PR into develop; move TASK-75 to Done.
