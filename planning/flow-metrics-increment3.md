# Flow metrics — 2026-11-29 to 2026-12-13

- Range: 2026-11-29 to 2026-12-13 inclusive (UTC), pull requests into `develop`.
- Run at commit `4ff0749` on 2026-12-23 14:51 UTC by `tools/flow_metrics.py`.
- Times in UTC. Durations in days with one decimal. First commit = earliest `authoredDate` on the branch.

## Headline

| Metric | Value |
|---|---|
| WIP (open pull requests now) | 0 |
| Throughput (merged in range) | 18 |
| Cycle time within 7 days | 18 of 18 (100.0%) |
| 85th percentile of cycle time (nearest rank) | 0.2 days |

## Reading the numbers

- The range starts on 29 November, the day after the Increment 2 report ends, and ends on 13 December, the day of the
  review.
- Pull requests whose first commit is not a `chore: start` commit: none. The first-commit times of all 18 match the
  `chore: start TASK-` commits in the local git history.
- Issue level: 8 issues have a merged pull request in the range; 8 of 8 (100.0%) have an issue cycle time within 7 days;
  the 85th percentile of issue cycle time (nearest rank) is 0.1 days. Limit: issue #18 (FR-04) also has pull requests 84
  to 90 in the Increment 2 report, so its time here covers only 116 and 118.
- Pull requests 122, 123, 124, 125, 126, 127 and 128 reference no issue. They are not in the issue table.
- Pull request 110 merged on 28 November after the Increment 2 report was made, so neither report counts it. The release
  pull request 131 went into main, not develop, so it is not counted.
- No pull request was merged between 4 and 13 December.
- Service level: the expectation of 85% within 7 days was met, by pull request (18 of 18) and by issue (8 of 8).

## Merged pull requests (cycle time)

| PR | Title | Issues | First commit | Merged | Cycle time (days) |
|---|---|---|---|---|---|
| 111 | feat: FR-10 Part A, invitation link and QR code on the server and the website (TASK-65) | #24 | 2026-11-28 17:05 | 2026-11-29 13:39 | 0.9 |
| 112 | feat: FR-10 Part B, the app opens an invitation link (TASK-66) | #24 | 2026-11-29 13:05 | 2026-11-29 13:42 | 0.0 |
| 113 | feat: FR-18 completion and drop-off analytics on the analytics page (TASK-68) | #32 | 2026-11-29 15:55 | 2026-11-29 16:41 | 0.0 |
| 114 | feat: FR-17 Part A, the multiple-answer question, reordering and preview (TASK-69) | #31 | 2026-11-29 18:16 | 2026-11-29 18:49 | 0.0 |
| 115 | feat: FR-17 Part B, the multiple-answer question in the app (TASK-70) | #31 | 2026-11-29 19:00 | 2026-11-29 19:13 | 0.0 |
| 116 | feat: showcase survey command with one example of each quality signal (TASK-71) | #18 | 2026-12-01 10:34 | 2026-12-01 10:58 | 0.0 |
| 117 | feat: FR-19 copy a survey and start from a template (TASK-72) | #33 | 2026-12-01 11:03 | 2026-12-01 11:18 | 0.0 |
| 118 | fix: showcase survey neutral text that the model labels neutral (TASK-74) | #18 | 2026-12-01 11:22 | 2026-12-01 11:33 | 0.0 |
| 119 | feat: FR-20 notification centre in the app (TASK-73) | #34 | 2026-12-01 11:35 | 2026-12-01 11:49 | 0.0 |
| 121 | docs: README, API contract and phase name match develop (TASK-67) | #120 | 2026-12-01 12:20 | 2026-12-01 15:20 | 0.1 |
| 122 | feat: website review fixes, batch 1 (TASK-75) | - | 2026-12-01 15:31 | 2026-12-01 16:40 | 0.0 |
| 123 | feat: role sidebar, survey actions menu and overview pages (TASK-76) | - | 2026-12-01 16:47 | 2026-12-01 21:13 | 0.2 |
| 124 | fix: app review fixes, server day and answer order (TASK-77) | - | 2026-12-01 21:25 | 2026-12-01 22:44 | 0.1 |
| 125 | feat: draft step bar and analytics tabs (TASK-78) | - | 2026-12-01 22:56 | 2026-12-02 10:47 | 0.5 |
| 126 | feat: one tab group, Arabic font, fewer back links, confirm dialog (TASK-79) | - | 2026-12-02 11:16 | 2026-12-02 12:08 | 0.0 |
| 127 | fix: fresh static files, table in its scroll box, one message for a wrong role (TASK-80) | - | 2026-12-02 12:28 | 2026-12-02 13:21 | 0.0 |
| 128 | fix: INTERNET permission and app name in the Android release manifest (TASK-82) | - | 2026-12-02 21:52 | 2026-12-02 22:14 | 0.0 |
| 129 | feat: measure NFR-01 API response time on the demo machine (TASK-83) | #37 | 2026-12-03 15:13 | 2026-12-03 15:32 | 0.0 |

## Issues (first commit of the earliest pull request to merge of the last)

| Issue | Pull requests | First commit | Last merge | Cycle time (days) |
|---|---|---|---|---|
| #18 | 116, 118 | 2026-12-01 10:34 | 2026-12-01 11:33 | 0.0 |
| #24 | 111, 112 | 2026-11-28 17:05 | 2026-11-29 13:42 | 0.9 |
| #31 | 114, 115 | 2026-11-29 18:16 | 2026-11-29 19:13 | 0.0 |
| #32 | 113 | 2026-11-29 15:55 | 2026-11-29 16:41 | 0.0 |
| #33 | 117 | 2026-12-01 11:03 | 2026-12-01 11:18 | 0.0 |
| #34 | 119 | 2026-12-01 11:35 | 2026-12-01 11:49 | 0.0 |
| #37 | 129 | 2026-12-03 15:13 | 2026-12-03 15:32 | 0.0 |
| #120 | 121 | 2026-12-01 12:20 | 2026-12-01 15:20 | 0.1 |

## Throughput per ISO week

| Week | Merged pull requests |
|---|---|
| 2026-W48 | 5 |
| 2026-W49 | 13 |
| 2026-W50 | 0 |

## WIP and work item age (open pull requests now: 0)

| PR | Title | Issues | First commit | Age (days) |
|---|---|---|---|---|

## Service level

- Cycle times within 7 days: 18 of 18 (100.0%).
- 85th percentile of the cycle times (nearest rank): 0.2 days.

## Not measured

- In Progress (a branch without a pull request) is not counted in WIP: reading the board needs the `project` scope on the gh token.
