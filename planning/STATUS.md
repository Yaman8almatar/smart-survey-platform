# STATUS — 2026-11-29
Branch: feat/fr17-builder-server-web
Task: TASK-69 — FR-17 Part A: multiple-answer question, reordering and preview (server and website)
Done: MULTI_SELECT type + AnswerSelection (migration 0019, not applied); submit/draft rules, API, analytics, export, response page.
Done: move_question (Move up / Move down on draft surveys) and the owner-only survey preview page.
Changes: 27 modified, 9 new, 0 deleted — services/response_service.py, services/question_service.py, apps/core/models/answer_selection.py, apps/surveys/templates/surveys/preview_survey.html, planning/API.md
Tests: whole suite 1837 passed (92 new in 6 files; 1745 before); full suites run in CI
Check: OK (System check identified no issues); makemigrations --check: No changes detected
Committed: yes, in the TASK-69 feature commit with this file
Open questions: test_question_form.py was updated to add the new type (it pins the type list; outside the brief's allowed test changes)
Next: OPS applies migration 0019 after the merge; TASK-70 (FR-17 Part B, the app)
