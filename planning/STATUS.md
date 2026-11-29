# STATUS — 2026-11-29
Branch: feat/fr17-multi-answer-app
Task: TASK-70 — FR-17 Part B, the multiple-answer question in the app (Refs #31)
Done: QuestionType.multi + Answer.options (set equality), draft restore/keptFor, selected_option_ids body;
  screen hint "Choose all that apply.", tick toggling, review joined in shown order; AnswerOption(multiple:) rounded square.
Changes: 5 modified, 3 new, 0 deleted — answer_models.dart, answer_repository.dart, survey_answer_screen.dart, answer_option.dart, 3 new test files
Tests: new files 21 passed (model 11, flow 6, widget 4); full Flutter suite 287 passed (266 before); flutter analyze no issues; full suites run in CI
Check: OK (System check identified no issues)
Committed: yes (see PR)
Open questions: none
Next: review and merge the PR; advisor's OPS step publishes a survey with a multiple-answer question
