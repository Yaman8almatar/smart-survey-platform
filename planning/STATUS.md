# STATUS — 2026-12-01
Branch: fix/showcase-neutral-text
Task: TASK-74 — showcase survey: a neutral text the model labels neutral
Done: T3 in build_showcase_survey and its test replaced with "بعض الأيام يصل الباص في موعده وبعضها يتأخر."
  (old text labelled POSITIVE 0.574 on the laptop; new one NEUTRAL 0.933 by the same model). Nothing else changed.
Changes: 3 modified, 0 new, 0 deleted — build_showcase_survey.py, tests/commands/test_build_showcase_survey.py, planning/STATUS.md
Tests: test_build_showcase_survey.py 24 passed; whole suite on the laptop 1887 passed; full suites run in CI
Check: OK (System check identified no issues)
Committed: yes (fix commit on fix/showcase-neutral-text)
Open questions: none
Next: review and merge the PR into develop; then the user runs build_showcase_survey and the analysis worker
