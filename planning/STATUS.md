# STATUS — 2026-12-01
Branch: feat/fr19-templates-copy
Task: TASK-72 — FR-19: copy a survey, and start a survey from a template (server and website)
Done: SurveyService.copy_survey, list_templates, create_from_template; three templates in services/survey_templates.py.
  Website: Copy on every list row, "New from template", templates page, copy/use URLs; two MATRIX rows.
  Separate commit: account email tests pin DEFAULT_FROM_EMAIL with an autouse settings fixture.
Changes: 5 modified, 5 new, 0 deleted — services/survey_service.py, services/survey_templates.py, apps/surveys/views.py, surveys/survey_templates.html, tests/services/test_survey_copy.py
Tests: new + changed files 143 passed (copy 8, templates 6, views 8, role matrix incl. 4 new); whole suite on the laptop 1887 passed; full suites run in CI
Check: OK (System check identified no issues); makemigrations --check: No changes detected
Committed: yes (feat commit on feat/fr19-templates-copy)
Open questions: a 260-character source title cannot be stored (varchar 255); the test uses a 252-character title, so "Copy of " + title is 260 and is cut to 255
Next: review and merge the FR-19 PR into develop; move #33 to Done at merge
