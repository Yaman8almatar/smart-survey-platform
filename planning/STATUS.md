# STATUS — 2026-12-03
Branch: feat/t3-nfr01-timing
Task: TASK-83 — T-3: measure NFR-01 (API response time) on the demo machine (issue #37)
Done: new command measure_api_timing times the 12 respondent API rows (+4 informational web pages) inside one rolled-back
  transaction; laptop run (30 runs): NFR-01: 360 of 360 API requests (100.0%) answered within 2,000 ms; target 95%: MET.
Changes: 2 modified, 4 new, 0 deleted — backend/apps/core/management/commands/measure_api_timing.py, backend/tests/commands/test_measure_api_timing.py, evaluation/results/nfr01/, README.md, planning/STATUS.md
Tests: test_measure_api_timing.py 7 passed; whole suite once 2032 passed (2025 before + 7 new); full suites run in CI
Check: OK (System check identified no issues); makemigrations --check: No changes detected
Committed: yes (start 6157caa; feat commit on this branch)
Open questions: none
Next: review and merge the TASK-83 PR into develop
TASK-84 (2026-12-13, docs/diagrams-v2-seq): design-level sequence diagrams to standard v2 — 84 diagrams (.puml + 300-dpi .png) in diagrams/g1v2/seq, listed in diagrams/g1v2/seq/INDEX.md; RULES PASS 84, ALL PASS 84.
