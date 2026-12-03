# NFR-01 measurement: API response time

- Date and time: 2026-12-03 18:24 (Asia/Damascus)
- Git commit: 6157caa
- Python 3.11.9, Django 5.2.19
- Platform: Windows-10-10.0.26300-SP0
- Processor: Intel64 Family 6 Model 154 Stepping 4, GenuineIntel
- CPU count: 12
- Database: users Service Provider 2, Respondent 548, Admin 1; surveys Draft 1, Pending review 0, Published 5, Paused 0, Closed 8; responses 55
- Timed calls per row (--runs): 30, after 2 warm-up calls

## API (Section A, the NFR-01 verdict)

| Row | Request | Count | Median ms | P95 ms | Max ms | Over 2,000 ms |
|---|---|---:|---:|---:|---:|---:|
| 1 | `POST /api/v1/auth/token/` | 30 | 642.5 | 686.4 | 700.7 | 0 |
| 2 | `POST /api/v1/auth/token/refresh/` | 30 | 23.6 | 26.6 | 29.8 | 0 |
| 3 | `GET /api/v1/me/` | 30 | 3.4 | 4.5 | 4.9 | 0 |
| 4 | `GET /api/v1/me/profile/` | 30 | 6.0 | 7.0 | 7.0 | 0 |
| 5 | `GET /api/v1/profile/options/` | 30 | 1.2 | 2.1 | 2.5 | 0 |
| 6 | `GET /api/v1/surveys/eligible/` | 30 | 15.1 | 16.1 | 16.3 | 0 |
| 7 | `GET /api/v1/surveys/<id>/` | 30 | 18.0 | 22.2 | 65.8 | 0 |
| 8 | `GET /api/v1/invitations/<token>/` | 30 | 7.7 | 8.8 | 10.4 | 0 |
| 9 | `PUT /api/v1/surveys/<id>/draft/` | 30 | 31.9 | 35.5 | 36.6 | 0 |
| 10 | `GET /api/v1/surveys/<id>/draft/` | 30 | 14.6 | 16.4 | 16.4 | 0 |
| 11 | `POST /api/v1/surveys/<id>/responses/` | 30 | 77.3 | 104.0 | 122.2 | 0 |
| 12 | `GET /api/v1/me/responses/` | 30 | 6.5 | 8.2 | 8.4 | 0 |

## Web pages (Section B, informational)

Pages of the largest survey (36 responses), opened as its owner.

| Row | Request | Count | Median ms | P95 ms | Max ms | Over 2,000 ms |
|---|---|---:|---:|---:|---:|---:|
| survey_list | `GET /surveys/` | 30 | 16.2 | 17.8 | 21.2 | 0 |
| analytics_dashboard | `GET /analysis/surveys/<id>/` | 30 | 88.3 | 209.9 | 214.1 | 0 |
| response_list | `GET /analysis/surveys/<id>/responses/` | 30 | 64.8 | 81.0 | 187.0 | 0 |
| response_export_csv | `GET /analysis/surveys/<id>/responses/export/csv/` | 30 | 98.7 | 208.9 | 208.9 | 0 |

## Verdict

NFR-01: 360 of 360 API requests (100.0%) answered within 2,000 ms; target 95%: MET.

## Method and limits

- In-process test client: the HTTP server and the network are not in the time. On one machine they add little, but the number is the server's processing time.
- One client, no concurrent load.
- Registration is not measured, because it sends a real email.
- The web pages are informational and not part of the verdict.
- The measurement survey and accounts are created and rolled back: nothing measured stays in the database.
