# STATUS — 2026-12-21
Branch: fix/web-login-limit
Task: TASK-89 — limit log-in attempts on the website and keep spaces in website passwords (D-435, D-436; FR-15, T-4)
Done: login_view allows 10 POSTs a minute per REMOTE_ADDR (auth_token rate, DRF SimpleRateThrottle, own counter), then
  answers 429 with "Too many log-in attempts. Wait a minute and try again."; GET is never counted or refused.
  strip=False on the five password fields of the log-in and registration forms.
Changes: 3 modified, 1 new, 0 deleted — backend/apps/users/views.py, backend/apps/users/forms.py,
  backend/tests/views/test_web_login_limit.py, planning/STATUS.md
Tests: backend 2042 passed (baseline 2032 + 10); 7 of the 10 new tests failed before the change; full suites run in CI
Check: OK (System check identified no issues)
Committed: yes (start 90e9373; tests 5e3d951; fix cbe3346 + this status commit)
Open questions: behind a reverse proxy REMOTE_ADDR is the proxy, so all website visitors would share one count
Next: user opens the PR with the printed gh pr create command; Hasan or Yousef approves; merge into develop
