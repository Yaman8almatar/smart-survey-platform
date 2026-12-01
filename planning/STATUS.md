# STATUS — 2026-12-01
Branch: feat/showcase-survey
Task: TASK-71 showcase survey command (one example of each quality signal and sentiment label)
Done: build_showcase_survey builds one published survey of provider@demo.com with 10 responses through the services,
checks every verdict (flags, score, band) and fails on a difference; --delete and --seed; 24 new tests.
Changes: 1 modified, 2 new, 0 deleted — backend/apps/core/management/commands/build_showcase_survey.py,
backend/tests/commands/test_build_showcase_survey.py, planning/STATUS.md
Tests: tests/commands/test_build_showcase_survey.py 24 passed; whole suite 1859 passed, 2 failed (pre-existing on develop:
test_account_email_service sender address from local .env); full suites run in CI
Check: OK (System check identified no issues); makemigrations --check: No changes detected
Committed: yes, in the TASK-71 feat commit
Open questions: none
Next: OPS step runs build_showcase_survey on the laptop after the merge, then the analysis worker labels the texts.
