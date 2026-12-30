# Smart Survey Platform

Smart Survey Platform is a web-based survey management system designed to create targeted surveys, collect responses from eligible respondents, and analyze results using statistical dashboards and AI-based sentiment analysis.

The platform was developed as an academic software engineering project with a strong focus on layered architecture, separation of concerns, clean service logic, and traceable requirements.

---

## Project Overview

Traditional survey systems often distribute surveys without ensuring that the right respondents participate. They may also lack duplicate-response prevention, automated analysis of open-text answers, and platform-level administrative reporting.

Smart Survey Platform addresses these limitations by providing:

- Role-based access for service providers, respondents, and administrators.
- Demographic profile management for respondents.
- Survey targeting based on demographic criteria.
- Eligible survey filtering.
- Duplicate-response prevention.
- AI-based sentiment analysis for open-text answers.
- Detailed survey analytics for service providers.
- System-level reports for administrators.

---

## Graduation 1 (in progress)

Graduation 1 (October 2026 to January 2027) extends the platform with a Flutter mobile app for respondents,
richer targeting, a response-quality engine, and sentiment analysis of Arabic (MSA) and English open answers.
The team works with Kanban: a defined workflow with work-in-progress limits on the
[GitHub Projects board](https://github.com/users/Yaman8almatar/projects/1), and a release reviewed with the
supervisor every two weeks, starting 2026-11-02. The workflow and its policies are in
[`planning/KANBAN.md`](planning/KANBAN.md).

- Released: Increment 1 (`v1.2-increment1`), Increment 2 (`v1.3-increment2`) and Increment 3 (`v1.4-increment3`,
  14 December 2026), each reviewed with the supervisor as a two-weekly Kanban release.
- Increment 4 is the feature freeze of 27 December 2026, tagged `v1.5-increment4`: a bottom navigation bar and motion in
  the app, an app that runs with no network, a log-in limit on the website, and the design diagrams. It adds no new
  requirement.
- All twenty Graduation 1 requirements, FR-01 to FR-20, are built (see Core Features). They are tracked as issues in
  the [Product Backlog](https://github.com/users/Yaman8almatar/projects/1).
- Board and workflow: [`planning/KANBAN.md`](planning/KANBAN.md). Flow metrics per Increment:
  [`planning/flow-metrics-increment1.md`](planning/flow-metrics-increment1.md),
  [`planning/flow-metrics-increment2.md`](planning/flow-metrics-increment2.md) and
  [`planning/flow-metrics-increment3.md`](planning/flow-metrics-increment3.md).
- Design notes (Mermaid): [`diagrams/`](diagrams/README.md). The report's figures are in
  [`diagrams/g1v2/`](diagrams/g1v2/README.md), except the system block diagram, the data-flow diagram and three charts,
  which have no v2 version and stay current in [`diagrams/g1/`](diagrams/g1/README.md). The rest of `diagrams/g1/` is
  the earlier set, of 28 November 2026, kept as history.
- Graduation 1 report (PDF and Word) and Seminar 1 slides:
  [`documentation/graduation-1/`](documentation/graduation-1/).
- Releases: `v1.0-junior-final` (junior project),
  `v1.1-iteration0` (Inception phase, Seminar 1; the tag keeps the phase's earlier name),
  `v1.1.1` and `v1.1.2` (patch releases), `v1.2-increment1` and `v1.3-increment2` (Increments 1 and 2),
  `v1.4-increment3` and `v1.5-increment4` (Increments 3 and 4).

---

## Main User Roles

Respondents answer in the app only; the website's respondent page sends them to the app. Providers and the
administrator use the website.

### Service Provider

A service provider can, on the website:

- Create surveys from scratch, from one of three built-in templates, or as a copy of an existing survey (FR-19).
- Update survey data while the survey is a draft.
- Add, reorder and preview questions, including multiple-answer questions (FR-17).
- Define targeting criteria on the extended profile and see how many respondents are eligible (FR-03).
- Submit surveys for review, schedule start and end, set a target response count, pause, resume and close (FR-11, FR-12).
- Share an invitation link and its QR code (FR-10).
- View analytics, individual responses with quality flags, and completion figures, and export results (FR-07,
  FR-13, FR-14, FR-18).

### Respondent

A respondent can, in the Flutter app:

- Create an account, confirm the email and log in.
- Manage the demographic profile.
- View eligible surveys, ranked by match.
- Answer eligible surveys, save a draft and resume it later.
- Open a survey from an invitation link.
- Receive notifications about new matching surveys and surveys about to close.
- View surveys already answered.

### System Administrator

A system administrator can, on the website:

- Manage user accounts.
- Activate, suspend, or soft-delete accounts.
- Approve or reject surveys before they are published.
- View system reports.
- Monitor users, surveys, responses, and platform activity.

---

## Core Features

- User registration and authentication.
- Role-based navigation and authorization.
- Survey creation and management.
- Question types:
  - Multiple choice.
  - Multiple answers.
  - Rating scale.
  - Open-text questions.
- Targeting criteria based on demographic data.
- Eligible surveys for respondents.
- Single-response enforcement per respondent per survey.
- Sentiment analysis for open-text answers.
- Provider analytics dashboard.
- Admin system reports with charts.
- Answered surveys for respondents.
- Survey action restrictions based on survey status.

Graduation 1 requirements (all built and released):

- FR-01 Respondent mobile app in Flutter with secure login, covering everything the respondent web pages offered.
- FR-02 Extended demographic profile with fixed lists and a profile-completion percentage.
- FR-03 Advanced targeting with the extended profile and several governorates; eligible respondents counted before publishing.
- FR-04 Response quality engine: attention checks, speeding and straight-lining detection, duplicate-device flags, a quality score; flagged responses are kept and the provider decides.
- FR-05 Sentiment analysis of open-text answers in Arabic (MSA) and English, with a summary per question and per group.
- FR-06 Answering experience: progress bar, required-question validation, skippable optional questions, draft and resume.
- FR-07 Individual response view with quality flags and sentiment labels; include or exclude a response.
- FR-08 Personal survey list ranked by match, with question count, expected time and closing date, search and filters.
- FR-09 Pseudonymous responses: the provider never sees name or email; results open from 5 responses.
- FR-10 Invitation link per survey with one-click copy and a QR code; it opens the survey in the app after log-in and the eligibility check.
- FR-11 Survey lifecycle: scheduled start and end, automatic close at a target response count, pause and resume.
- FR-12 Survey review: the administrator approves or rejects each survey, with a reason, before it is published.
- FR-13 Advanced analytics: filters by gender, age and governorate, cross-tabulation, responses over time.
- FR-14 Export of results and quality flags to Excel and CSV.
- FR-15 Account security: email confirmation, password recovery, role permissions enforced in the service layer.
- FR-16 Randomized order of questions and answer options, set per survey and fixed per respondent.
- FR-17 Survey builder: a multiple-answer question type, reordering of questions, and a read-only preview.
- FR-18 Completion and drop-off analytics: started versus submitted, drop-off by question, median completion time.
- FR-19 Three built-in survey templates and copying an existing survey into a new draft.
- FR-20 In-app notification centre for respondents: new matching surveys and reminders before a survey closes.

FR-10, FR-17, FR-18, FR-19 and FR-20 were released in Increment 3 (`v1.4-increment3`).

---

## Architecture

The system is a three-tier client-server system (client, Django application server, PostgreSQL). Inside the
Django server the code is organised in three logical layers (Fowler, *Patterns of Enterprise Application
Architecture*):

```text
Presentation Layer   DRF API views + serializers (REST, for the Flutter app)
                     Django views + templates (MVT, for provider and admin pages)
Business Layer       services/        Service Layer pattern: business rules and workflows
Data Source Layer    repositories/    Repository pattern: all database queries (Django ORM)
                     infrastructure/  Gateway pattern: the SentimentAnalyzer gateway and its two adapters,
                                      LocalTransformersAnalyzer (default, local model) and the Hugging Face
                                      adapter (remote fallback)
Domain Model         apps/core/models Django models (Active Record), used by the business and data source layers
```

This structure separates responsibilities and prevents direct database access from the presentation layer.

Sentiment analysis does not run in the web request. A submit stores the response and a pending sentiment result for
each open-text answer; a separate analysis worker process (`manage.py run_analysis_worker`) labels them through the
`SentimentAnalyzer` gateway. The web process never loads the model.

---

## Main Services

Classes in `backend/services/`:

- `AccountEmailService`: confirmation and password-recovery emails (FR-15), with `EmailConfirmationTokenGenerator`.
- `AdminService`: account management and system reports.
- `AnalysisService`: sentiment queue, the worker's batches, and survey analytics.
- `AuthenticationService`: registration and credential checks.
- `CompletionService`: started, submitted and drop-off figures (FR-18).
- `HealthService`: the health probes.
- `ProfileService`: the respondent profile.
- `QualityService`: response evidence, quality flags and score (FR-04).
- `QuestionService`: questions of draft surveys.
- `ResponseReviewService`: individual responses, include or exclude (FR-07, FR-09).
- `ResponseService`: answer validation, drafts and submission.
- `SurveyReviewService`: the administrator's approve or reject (FR-12).
- `SurveyService`: survey workflows, eligibility and the eligible list.
- `TargetingService`: targeting criteria and respondent matching.

Helper modules without a class: `completion_rules.py`, `disclosure.py`, `expected_time.py`, `presentation_order.py`,
`quality_rules.py`, `survey_access.py`, `survey_templates.py`, `text_language.py`.

---

## Main Repositories

Classes in `backend/repositories/`:

- `AnalysisRepository`: sentiment results.
- `DraftRepository`: response drafts.
- `HealthRepository`: the readiness probe's database round trip.
- `ProfileRepository`: respondent profiles.
- `QualityRepository`: response quality evidence.
- `QuestionRepository`: questions and options.
- `ResponseRepository`: responses, answers and response metrics.
- `SurveyRepository`: surveys and survey report metrics.
- `TargetingRepository`: targeting criteria.
- `UserRepository`: user accounts and account metrics.

Helper module without a class: `date_ranges.py`.

---

## Technology Stack

Versions are the ones pinned in the file named in the last column.

| Technology | Version | Purpose | Pinned in |
|---|---|---|---|
| Python | 3.11 | Main programming language | `.github/workflows/django-ci.yml` |
| Django | 5.2.19 | Web framework and ORM | `backend/requirements.txt` |
| Django REST framework | 3.17.2 | Respondent REST API | `backend/requirements.txt` |
| Simple JWT | 5.5.1 | API access and refresh tokens | `backend/requirements.txt` |
| drf-spectacular | 0.30.0 | OpenAPI schema and Swagger UI | `backend/requirements.txt` |
| PostgreSQL | 15 | Relational database | `docker-compose.yml` |
| Flutter | 3.41.9 | Respondent app (Android and web) | `.github/workflows/flutter-ci.yml` |
| PyTorch | 2.15.0 | Model runtime of the analysis worker | `backend/requirements-ml.txt` |
| Transformers | 5.23.0 | Sentiment model of the analysis worker | `backend/requirements-ml.txt` |
| openpyxl | 3.1.5 | Excel export | `backend/requirements.txt` |
| segno | 1.6.6 | QR codes of invitation links | `backend/requirements.txt` |
| Redis (optional) | client 5.0.3 | Shared cache for throttling counters | `backend/requirements.txt` |
| Bootstrap | 5.3.3 | Website styling, served from `backend/static/vendor/` (no CDN) | `backend/static/vendor/bootstrap/` |
| Chart.js | 4.4.1 | Website charts, served from `backend/static/vendor/` (no CDN) | `backend/static/vendor/chartjs/` |
| pytest | 8.1.1 | Backend tests | `backend/requirements.txt` |
| Docker | - | Local PostgreSQL; optional production-style stack | `docker-compose.yml` |
| GitHub Actions | - | CI: Django CI, Flutter CI, Prod stack smoke | `.github/workflows/` |

---

## AI Integration

Open-text answers are labelled by a pretrained sentiment model (no training) in a separate analysis worker process.
The worker is the management command `run_analysis_worker`:

- `run_analysis_worker` runs until Ctrl+C, one batch after another.
- `run_analysis_worker --once` runs one batch and exits.
- `run_analysis_worker --check` labels three fixed sentences (English and Arabic) with the configured analyzer and
  exits; it touches no database row.

```text
ResponseService.submit_response -> AnalysisService.queue_open_text_answers -> sentiment result PENDING
run_analysis_worker -> AnalysisService.process_pending_batch -> SentimentAnalyzer
    SentimentAnalyzer = LocalTransformersAnalyzer (default, SENTIMENT_ANALYZER=local)
                      | Hugging Face adapter     (remote fallback, SENTIMENT_ANALYZER=huggingface)
```

- The default model is `clapAI/roberta-base-multilingual-sentiment`, run on the CPU with no network. Before it is
  loaded, every model file is checked against the committed manifest in `backend/infrastructure/model_manifests/`;
  any other file makes the worker refuse to analyse.
- The `SentimentAnalyzer` gateway (`backend/infrastructure/sentiment_analyzer.py`) keeps the service layer independent
  of the model and of any external communication.
- Each result is labelled Positive, Neutral or Negative, with a score.
- A result stays pending until the worker processes it; the web process never loads the model.
- The worker takes results in batches of 8 (`BATCH_SIZE`). A result has at most 3 attempts (`MAX_ATTEMPTS`); when the
  model is unavailable it is retried after 30 seconds, then after 120 seconds (`RETRY_DELAYS_SECONDS`), and marked
  failed after the last attempt. Configuration, payment and bad-output errors fail at once.
- A failed result never removes the response: the submitted answers are kept.
- The Hugging Face fallback runs a different model, because the Hugging Face router does not serve the default one
  (see `backend\.env.example`).

---

## Database Main Entities

The system uses the following main data entities:

- User
- RespondentProfile
- Survey
- Question
- QuestionOption
- TargetingCriteria
- Response
- ResponseDraft
- ResponseQuality
- Answer
- AnswerSelection
- SentimentAnalysisResult

---

## Survey Lifecycle

A survey has one of five statuses (`SurveyStatus` in `backend/core/enums.py`): DRAFT, PENDING_REVIEW, PUBLISHED,
PAUSED, CLOSED.

```text
(create)        -> DRAFT
DRAFT           -> PENDING_REVIEW   provider submits for review
PENDING_REVIEW  -> PUBLISHED        administrator approves
PENDING_REVIEW  -> DRAFT            administrator rejects, with a reason
PUBLISHED       -> PAUSED           provider pauses
PAUSED          -> PUBLISHED        provider resumes
PUBLISHED       -> CLOSED           provider closes, closing date passed, or target response count reached
PAUSED          -> CLOSED           provider closes, or closing date passed
DRAFT or CLOSED -> (deleted)        provider deletes a survey with no responses
```

Action rules:

- Only draft surveys can be edited.
- A published survey takes responses from eligible respondents between its start and end dates.
- Paused and closed surveys take no responses.
- Invalid actions are hidden or blocked based on the current survey status.

The full state machine, with each guard, is in
[`diagrams/state-survey-lifecycle.md`](diagrams/state-survey-lifecycle.md).

---

## Admin Reports

The administrator dashboard includes platform-level reports such as:

- Total users.
- Total surveys.
- Total responses.
- Active surveys.
- Users by type.
- Surveys by status.
- Responses over time.
- User growth over time.
- Most active surveys.

These reports provide an operational overview of the platform.

---

## Project Structure

The repository is a monorepo: the Django backend lives in `backend/` and the Flutter respondent app in `frontend/`.

```text
smart-survey-platform/
├── backend/                  Django project (run all Python commands from here)
│   ├── manage.py
│   ├── config/               settings, URLs, ASGI/WSGI
│   ├── apps/                 Django apps: views, forms, URLs, models, migrations
│   ├── core/                 shared enums and exceptions
│   ├── services/             business rules and workflows
│   ├── repositories/         database access (Django ORM)
│   ├── infrastructure/       SentimentAnalyzer gateway, its local and Hugging Face adapters, model manifests
│   ├── templates/  static/
│   ├── tests/                pytest: services/, repositories/, api/, views/, commands/, infrastructure/, config/
│   ├── requirements.txt  requirements-ml.txt  pytest.ini  .env.example
├── frontend/                 Flutter respondent app (Android and web)
├── diagrams/                 Mermaid design notes; g1v2/ holds the Graduation 1 report's figures; g1/ the earlier set,
│                             with the block diagram, data-flow diagram and three charts that are still current
├── evaluation/               T-2 sentiment model evaluation (protocol, scripts, results)
├── tools/                    flow-metrics script for the Kanban reports
├── documentation/
│   ├── junior/               junior project documents
│   └── graduation-1/         Graduation 1 report and slides
├── planning/                 status, Kanban workflow, API contract, backend audit
├── .github/workflows/        CI (Django CI, Flutter CI)
├── docker-compose.yml        PostgreSQL 15 for local development
├── docker-compose.prod.yml   optional production-style stack (not used by the demo)
├── CONTRIBUTING.md           workflow, branching and commit rules
└── README.md
```

---

## Local Setup

Commands are for the Windows Command Prompt (CMD). Requirements: Python 3.11, Docker Desktop, Git, and, for the
respondent app, Flutter 3.41.9 (the version pinned in `.github/workflows/flutter-ci.yml`).

### 1. Clone the repository

```cmd
git clone https://github.com/Yaman8almatar/smart-survey-platform.git
cd /d smart-survey-platform
```

### 2. Create the virtual environment (repository root)

```cmd
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### 3. Configure environment variables (repository root)

```cmd
copy backend\.env.example backend\.env
```

Edit `backend\.env` and set `SECRET_KEY` and `DEVICE_HASH_KEY`, each to its own value made with the command
written in `backend\.env.example`, run with the project's Python:

```cmd
.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(50))"
```

The database values already match `docker-compose.yml` (`DB_HOST=127.0.0.1`, `DB_PORT=5432`).
Never commit `backend\.env`.

### 4. Start PostgreSQL (repository root)

Start Docker Desktop and wait until it is running, then:

```cmd
docker compose up -d
```

### 5. Migrate, seed and run (from backend)

Activate the virtual environment first (`.venv\Scripts\activate.bat` from the repository root), so that `python` is
the project's Python.

```powershell
cd backend
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

### 6. Start the analysis worker (its own window)

Sentiment results stay pending until the analysis worker runs. The worker labels open-text answers with M4
(`clapAI/roberta-base-multilingual-sentiment`) on this laptop's CPU, with no network and no paid service; the web
process never loads the model. Every model file is checked against the committed manifest in
`backend\infrastructure\model_manifests\` (the files T-2 evaluated); any other file makes the worker refuse to
analyse.

1. Once, from the repository root, install the model runtime:

   ```cmd
   .venv\Scripts\python.exe -m pip install -r backend\requirements-ml.txt
   ```

2. Check that the three `SENTIMENT_` values from `backend\.env.example` are in `backend\.env`.
3. From `backend\`, check the analyzer (it labels three fixed sentences and exits):

   ```cmd
   cd /d backend
   ..\.venv\Scripts\python.exe manage.py run_analysis_worker --check
   ```

4. Start the worker in a third window, from `backend\` (Ctrl+C stops it):

   ```cmd
   ..\.venv\Scripts\python.exe manage.py run_analysis_worker
   ```

### 7. Run the respondent app (its own window)

The Flutter app is for respondents; providers and the administrator use the website. From the repository root:

```cmd
cd /d frontend
flutter pub get
flutter run --no-pub --no-web-resources-cdn -d chrome --web-port 5000
```

Keep `--web-port 5000`: invitation links open the app at `http://localhost:5000`. More in
[`frontend/README.md`](frontend/README.md).

### Optional: production-style stack

`docker-compose.prod.yml` is optional. Daily work and the demo use `docker-compose.yml` only.
It runs PostgreSQL, Redis, the Gunicorn web server and one analysis worker (`python manage.py run_analysis_worker`) under the project name
`smart-survey-prod`, with its own database volume, so it never touches the demo database.

```cmd
copy backend\.env.prod.example backend\.env.prod
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml down
```

Edit `backend\.env.prod` first and replace every `change-this` value. Never commit `backend\.env.prod`.
Port 8000 must be free, so stop `runserver` before starting the stack.


---

## Demo Accounts

```text
Admin:
admin@demo.com / DemoPass123!

Service Provider:
provider@demo.com / DemoPass123!

Respondent:
respondent@demo.com / DemoPass123!
```

---

## Testing

Backend, from `backend\` (PostgreSQL must be running):

```cmd
..\.venv\Scripts\python.exe -m pytest tests -q
..\.venv\Scripts\python.exe manage.py check
```

Respondent app, from `frontend\`:

```cmd
flutter analyze
flutter test
```

Continuous integration (`.github/workflows/`) runs three workflows: **Django CI** (system checks and the backend
tests), **Flutter CI** (`flutter analyze` and `flutter test`) and **Prod stack smoke** (builds and starts the
production-style stack and runs one worker batch).

NFR-01 (API response time) was measured on 2026-12-03 on the demo machine, with one client and no concurrent load:
360 of 360 API requests were answered within 2,000 ms, against a target of 95%
([`evaluation/results/nfr01/summary.md`](evaluation/results/nfr01/summary.md)).

---

## Project Quality Rules

The project follows these engineering rules:

- Views delegate business operations to services.
- Services contain business rules and workflow logic.
- Repositories isolate database queries.
- Sentiment analysis is isolated behind the `SentimentAnalyzer` gateway (`infrastructure/sentiment_analyzer.py`) in the data source layer.
- Models represent persistent domain entities.
- Duplicate responses are blocked by business logic.
- Survey actions are restricted by survey status.
- Sensitive configuration is stored in environment variables.

---

## Academic Notes

This project was developed as a software engineering academic project. It applies:

- Requirements analysis.
- Use case modeling.
- Activity diagrams.
- Class diagrams.
- ERD and relational schema.
- Layered architecture.
- Service-layer testing.
- AI integration.
- Admin reporting and analytics.

---

## Future Work

Graduation 2:

- FR-21 Respondent rewards.
- FR-22 Skip logic.
- FR-23 Administrator dashboard.
- FR-24 Respondent trust.
- FR-25 Provider notifications.

---

## License

This project is developed for academic purposes.
