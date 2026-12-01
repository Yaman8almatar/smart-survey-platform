# STATUS — 2026-12-01
Branch: feat/fr20-notification-centre
Task: TASK-73 — FR-20 notification centre in the app (bell, badge, Notifications screen)
Done: Pure rules (closing soon ≤2 days, new ≤7 days) and a per-user seen store (secure + memory).
  Bell with badge ("9+") first in the eligible list's AppBar; Notifications screen with sections, dots, refresh, error and empty states.
Changes: 2 modified, 6 new, 0 deleted — frontend/lib/features/notifications/, frontend/lib/core/notification_seen_store.dart, eligible_surveys_screen.dart, main.dart, test/features/notifications/
Tests: notifications + surveys tests: 61 passed; flutter test 287 -> 312 passed; flutter analyze no issues; full suites run in CI
Check: OK
Committed: yes — start commit 192eb0e; this file goes in the feature commit
Open questions: none
Next: review and merge the TASK-73 PR into develop
