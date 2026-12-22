# University Room Management & Smart Scheduling

[![CI](https://github.com/Ilahe2007/Software_Engineering_Final_Project/actions/workflows/ci.yml/badge.svg)](https://github.com/Ilahe2007/Software_Engineering_Final_Project/actions/workflows/ci.yml)
[![CD](https://github.com/Ilahe2007/Software_Engineering_Final_Project/actions/workflows/cd.yml/badge.svg)](https://github.com/Ilahe2007/Software_Engineering_Final_Project/actions/workflows/cd.yml)

UE606 Software Engineering final project.

**Live API:** [unispace-api-oeou.onrender.com](https://unispace-api-oeou.onrender.com/) · **Swagger UI:** [/docs/](https://unispace-api-oeou.onrender.com/docs/) · **Health Check:** [/health](https://unispace-api-oeou.onrender.com/health)

A web app to find free university rooms, book them for events, and
automatically assign rooms to lectures and exams without conflicts.

Built with Python and Flask.

## Running locally

```bash
git clone https://github.com/Ilahe2007/Software_Engineering_Final_Project.git
cd Software_Engineering_Final_Project
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/run.py --dev            # http://localhost:5000
pytest                             # run the tests
```

Open **http://localhost:5000/docs/** for the interactive API documentation
(Swagger UI). `GET /health` reports whether the app and its database are working;
Render uses this endpoint for deployment health checks.

`--dev` selects the development settings. Without it, and without `APP_ENV`, the
app starts in production mode and refuses to run until `DATABASE_URL` and
`SECRET_KEY` are set, so a deployment can never start with development settings
by accident.

### Configuration

| Variable                                                           | Default                      | Meaning                                                                                                                     |
| ------------------------------------------------------------------ | ---------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `APP_ENV`                                                          | `production`                 | `development`, `testing` or `production`                                                                                    |
| `DATABASE_URL`                                                     | SQLite file in development   | PostgreSQL URL, **required** in production                                                                                  |
| `SECRET_KEY`                                                       | development value            | **Required** in production                                                                                                  |
| `OPENING_HOUR` / `CLOSING_HOUR`                                    | `8` / `20`                   | Hours when rooms can be used                                                                                                |
| `RATE_LIMIT_LOGIN` / `RATE_LIMIT_REGISTER` / `RATE_LIMIT_PASSWORD` | `10/60` / `5/3600` / `5/900` | Attempts per IP per seconds; more answer 429 with `Retry-After`                                                             |
| `TRUSTED_PROXY_HOPS`                                               | `0` (`1` in `render.yaml`)   | Proxies in front of the API that append to `X-Forwarded-For`; the last one's entry is taken as the caller's IP              |
| `FLASK_PROXY_SECRET`                                               | not set                      | Shared with the frontend server (at least 32 bytes) so it can pass on the visitor's IP; set the same value on both services |
| `PORT`                                                             | `5000`                       | Set by Render                                                                                                               |

## Rooms

Everyone can browse rooms; only admins can change them. All paths start with `/api/v1`.

| Method         | Path               | Who              | What                                         |
| -------------- | ------------------ | ---------------- | -------------------------------------------- |
| GET            | `/rooms`           | everyone         | List active rooms, with optional filters     |
| GET            | `/rooms/{id}`      | everyone         | One room                                     |
| POST           | `/rooms`           | admin            | Create a room                                |
| PATCH          | `/rooms/{id}`      | admin            | Change some fields of a room                 |
| DELETE         | `/rooms/{id}`      | admin            | Deactivate a room (kept for booking history) |
| GET · POST     | `/room-types`      | everyone · admin | List or create room types                    |
| PATCH · DELETE | `/room-types/{id}` | admin            | Rename or delete a room type                 |
| GET · POST     | `/equipment`       | everyone · admin | List or create equipment                     |
| PATCH · DELETE | `/equipment/{id}`  | admin            | Rename or delete equipment                   |

**Filters for `GET /rooms`** (they can be combined, upper/lower case does not matter):

| Filter         | Example                         | Meaning                                                                     |
| -------------- | ------------------------------- | --------------------------------------------------------------------------- |
| `building`     | `building=B`                    | Rooms in building B                                                         |
| `min_capacity` | `min_capacity=30`               | At least 30 seats                                                           |
| `room_type`    | `room_type=lab`                 | Only labs                                                                   |
| `equipment`    | `equipment=projector,computers` | Each item is a separate requirement                                         |
| `match`        | `match=or,and`                  | One operator per gap, or a single operator for all gaps. Defaults to `and`. |

In Room Finder, click the **AND** or **OR** between two filters to change
how they combine. OR groups alternatives inside a green outline. AND requires
every group to match. The API reads building, minimum seats, room type and
each equipment item in that order, skipping empty fields. For example,
`building=B&room_type=lab&equipment=projector&match=or,and` finds rooms
in building B or labs elsewhere, all with a projector. Date and time always apply.

A room type or a piece of equipment cannot be deleted while a room still uses it.

## Availability

Shows when rooms are busy and when they are free, inside opening hours (08:00–20:00).

| Method | Path                                                        | What                                       |
| ------ | ----------------------------------------------------------- | ------------------------------------------ |
| GET    | `/availability?date=2026-12-01`                             | Busy and free times of every room that day |
| GET    | `/availability?start=2026-12-01T10:00&end=2026-12-01T12:00` | Rooms free for the whole window            |
| GET    | `/rooms/{id}/availability?date=2026-12-01`                  | One room's day                             |

The room filters above work here too, e.g. `&building=B&equipment=projector`.
Times are local university time without a timezone. A time range includes its
start and excludes its end, so `10:00–12:00` and `12:00–13:00` do not overlap.

**Adding a source of busy time.** Availability does not know where busy time
comes from. Each part registers its own source in `create_app()`:

```python
from app.availability.sources import register_busy_source

register_busy_source(app, BookingBusySource())   # e.g. confirmed bookings
```

A source is any class with `busy_slots(room_ids, start, end)` that returns a list
of `BusySlot`. Code that needs a yes/no answer, such as a booking check, can call
`get_availability_service().is_free(room_id, start, end)`.

## Logging in

Register with `POST /api/v1/auth/register`, log in with `POST /api/v1/auth/login`,
then send the token as `Authorization: Bearer <access_token>`. In Swagger UI
(`/docs/`) click **Authorize** and paste `Bearer <access_token>`.

Sign-up creates a student when the optional `admin_password` is blank or
omitted. To enable admin sign-up, set `ADMIN_REGISTRATION_PASSWORD` in the
local root `.env` or the deployed API environment and restart Flask. Anyone
with this shared secret can create an administrator. Leave it unset to disable
this option. Incorrect entries return a field error and create no account.
Sign in with your personal password.

Teachers register as students. An administrator can open **Admin → Users**
(`/admin/users`), search by name or email, select **Teacher** and confirm.
Changing roles signs the affected account out of all sessions.

Alternatively, create the first admin on the server:

```bash
cd src
APP_ENV=development flask --app run create-admin      # Linux / macOS
$env:APP_ENV="development"; flask --app run create-admin   # Windows PowerShell
```

An admin can then change roles with `PATCH /api/v1/auth/users/<id>/role`
(`student`, `teacher`, `admin`), list and search users with `GET /api/v1/auth/users`,
and block or unblock a user with `PATCH /api/v1/auth/users/<id>/active` (`is_active`).
Blocking ends the user's sessions and cancels their bookings that have not started. Anyone logged in can change their own password
with `POST /api/v1/auth/password` (`current_password`, `new_password`); this logs
out every other session. `DELETE /api/v1/auth/me` (`password`) deletes the
account and cancels its bookings that have not started yet. `PATCH /api/v1/bookings/<id>`
moves a booking to another time or room; the new slot goes through the same checks as a new
booking. See [docs/security.md](docs/security.md)
for how login, roles and bookings are protected.

## Notifications and operations

| Method | Path                                  | Who            | What                                                                     |
| ------ | ------------------------------------- | -------------- | ------------------------------------------------------------------------ |
| GET    | `/api/v1/notifications/me`            | Signed-in user | Notifications for their bookings and published schedules affecting them  |
| GET    | `/api/v1/admin/audit-log`             | Admin          | Booking and schedule publication events, with their actor and event time |
| GET    | `/api/v1/admin/stats?date=2026-12-01` | Admin          | Busy and free minutes and utilization percentage for each active room    |

Notifications and audit records are sorted newest first. Both endpoints accept
`limit` (1–100, default 50) and `offset` (default 0).
Booking notifications include `booking_id`. Schedule notifications include `schedule_id`.

Room utilization uses confirmed bookings and published academic activities
within the configured opening hours. Overlapping slots count once. If omitted,
`date` defaults to the server's current date.

## Database migrations

Schema changes are managed with Flask-Migrate (Alembic) under `migrations/`.
Docker and Render apply pending migrations automatically before starting
Gunicorn, and `python src/run.py --dev` runs them on startup.

```bash
PYTHONPATH=src APP_ENV=development flask --app run db-upgrade      # apply migrations
PYTHONPATH=src APP_ENV=development flask --app run db current      # show current revision
PYTHONPATH=src APP_ENV=development flask --app run db migrate -m "Describe change"
```

`db-upgrade` also safely adopts an existing database whose tables were created
before migrations were introduced, stamping the baseline revision without
dropping data.

## Importing data and seeding sample data

On startup, local development, Compose and the Render demo initialize an empty
room catalog with 10 sample rooms in Main and Lab, 4 room types and 5 equipment
items. This skips academic activities and leaves existing rooms, including
inactive ones, untouched. Set `SEED_DEMO_ROOMS=false` to start with an empty
catalog. Other production deployments default to disabled.

Administrators can import or update academic activities (lectures, tutorials,
exams, and meetings) from CSV or JSON files via `POST /api/v1/admin/sync`:

- Upload a `.csv` or `.json` file as `multipart/form-data` (field `file`, optional `format`).
- Or send a JSON body (`{"activities": [...]}` or a JSON array) or raw `text/csv`.
- Re-syncing is idempotent on `external_id`: existing activities are updated rather than duplicated, and invalid rows are reported in `errors` without dropping valid rows.

Realistic synthetic UFAZ datasets live in `data/sample_activities.csv` and
`data/sample_activities.json` (L0-L3 cohorts across Computer Science, Chemical
Engineering, Geophysical Engineering, Petroleum Engineering, and Chemistry).
Populate room types, equipment, rooms, and sample activities in one idempotent command:

```bash
PYTHONPATH=src APP_ENV=development flask --app run seed-data
PYTHONPATH=src APP_ENV=development flask --app run seed-data --source csv
PYTHONPATH=src APP_ENV=development flask --app run seed-data --file data/sample_activities.json
```

Inspect imported activities as an admin via `GET /api/v1/admin/activities`
(filters: `kind`, `status`, `source`, `course_code`, `room_id`, `unassigned`, `start`, `end`)
or fetch a single record with `GET /api/v1/admin/activities/<id>`.

## Checks before a pull request

```bash
pip install -r requirements.txt -r requirements-dev.txt
ruff check src tests
bandit -r src -q -ll
pytest --cov=app
```

For changes in `frontend/`:

```bash
cd frontend
npm ci
npm run lint
npm run typecheck
npm run build
```

CI runs the same checks, plus `pip-audit` and a secret scan, on every pull request.
The frontend job also runs the [Playwright flows](frontend/README.md) against
the production build and a disposable Flask database.

## Running with Docker

Start Next.js, Flask and PostgreSQL together:

```bash
docker compose up --build
```

Open [Room Finder](http://localhost:3000/rooms) or [Sign in](http://localhost:3000/login).
The Next.js container calls Flask over the Compose network at `http://web:5000`.
The API is also available at `http://localhost:5000` (health check at `/health`, Swagger UI at `/docs/`).
Set `FRONTEND_PORT` to change the browser port. Use localhost for local sign-in with secure cookies.
Gunicorn serves the API in the container. Database data is stored in the
`postgres_data` Docker volume, so it survives container restarts.
To customise settings locally, copy `.env.example` to `.env` and edit the values.

### Published API images (PW6)

After a push or merge to `main`, `.github/workflows/ci.yml` runs the backend,
frontend and secret checks. Once all checks pass, `.github/workflows/cd.yml`
builds the API image from the tested commit's root `Dockerfile` and publishes it to
`ghcr.io/ilahe2007/software_engineering_final_project`. Each successful run
pushes the full commit SHA tag and then updates `latest`. The commit SHA tag
lets you select the image for a specific revision.

To verify a release, open **Actions → CD → Publish API image to GHCR**
and confirm both tags on the repository's package page. Pull requests, failed
or cancelled CI runs and superseded commits skip publication.

## Render deployment (PW7)

The [public API](https://unispace-api-oeou.onrender.com/) and
[interactive Swagger demo](https://unispace-api-oeou.onrender.com/docs/)
are live. On 20 December 2026 at 10:56:49 UTC,
[`GET /health`](https://unispace-api-oeou.onrender.com/health) returned HTTP 200
with `{"database":"ok","status":"ok"}`. The [deployment record](docs/monitoring.md)
identifies the current and previous releases. The public Next.js demo is pending.

The [Render Blueprint](render.yaml) defines the Next.js frontend, Flask API
and managed PostgreSQL in Frankfurt. Both web services track `main` after CI.
Render supplies the public API URL to the frontend as `FLASK_API_ORIGIN`.
The two servers share a generated `FLASK_PROXY_SECRET` for login rate limiting.
Only Flask receives `SECRET_KEY` and the private `DATABASE_URL`.

The demo starts at the frontend's `/rooms` route. The frontend health check
uses `/login`. The API's `/health` also checks the database. The Blueprint
requests free plans. Render lists **6 January 2027** as the expiry date for
the current database. Preserve any needed data before then and review
[free plan limits](https://render.com/docs/free) before the demonstration.

## Monitoring and recovery (PW8)

The [incident report](docs/monitoring.md) records a public HTTP 502 incident,
UptimeRobot alert and recovery times, Render logs, and an isolated PostgreSQL
interruption and persistence test.

## Generate and publish an academic schedule

Send an admin bearer token with each request. Import or create activities in
`draft` status before generating a schedule.

1. `POST /api/v1/admin/schedule/generate` saves a draft and returns its
   `schedule_id`, proposed assignments, conflicts, and runtime in seconds.
2. `GET /api/v1/admin/schedule/conflicts?schedule_id=<id>` shows which
   activities could not be assigned and why each candidate room was rejected.
3. In **Review**, select another room for an activity. The frontend sends
   `PATCH /api/v1/admin/schedule/{schedule_id}/assignments/{activity_id}` with
   `{"room_id": 2}`. The server checks capacity, equipment, type and availability,
   keeps the other assigned rooms and retries unassigned activities. A rejected
   change leaves the draft intact. The public timetable changes only on publication.
4. `POST /api/v1/admin/schedule/publish` with `{"schedule_id": <id>}` publishes
   the assignments if every activity has a room and the plan is still valid.
   If a draft has conflicts or the activities or room availability change,
   resolve the issue and generate a new draft.

Published activities appear as busy time in room availability.

To notify affected teachers and students, include their account IDs for each
assigned activity in the publish request.

```json
{
  "schedule_id": 3,
  "activity_participants": [
    { "activity_id": 12, "user_ids": [41, 52] },
    { "activity_id": 13, "user_ids": [52] }
  ]
}
```

Use activity IDs from the draft's assignments and active teacher or student
account IDs. Every listed account gets one notification per publication, even
when it appears on several activities. Omit `activity_participants` to publish
and audit the schedule without sending notifications.

## Benchmark the Schedule Engine

From the repository root, with the project dependencies installed, run:

```bash
python -B src/benchmark_schedule.py --seed 42 --repeats 5
```

The script generates repeatable synthetic datasets with overlapping activities,
room requirements, and existing room blocks. It measures the greedy allocator,
including conflict reporting. Dataset generation, database access, and HTTP
requests are outside the timed interval. A case meets the two-second target
when its slowest run takes less than two seconds.

Sample results from five runs per dataset on Windows with Python 3.11.9:

| Activities | Rooms | Assigned | Unassigned | Median (s) |  Max (s) |
| ---------: | ----: | -------: | ---------: | ---------: | -------: |
|        100 |    20 |       64 |         36 |   0.003091 | 0.003166 |
|        200 |    35 |      135 |         65 |   0.012869 | 0.018531 |
|        300 |    50 |      234 |         66 |   0.034967 | 0.057738 |

## Benchmark bookings

The project targets booking validation and persistence under 500 ms. From the
repository root, with the project dependencies installed, run:

```bash
python -B src/benchmark_bookings.py --seed 42 --requests 50
python -B src/benchmark_bookings.py --database-url postgresql://user:pass@localhost:5432/scratch
```

Each timed request is a full `POST /api/v1/bookings`: token check, validation,
room lock, the chain of checks, the insert and commit, and the notification and
audit listeners. Building the dataset and logging in are outside the timed
interval. Some requests hit an existing booking and are rejected with 409; they
are timed too. A case meets the target when its slowest request takes less than
500 ms. `--database-url` drops and recreates every table in that database, so
point it only at a scratch database.

Sample results, 50 requests per case, on Windows with Python 3.12.13:

| Database              | Rooms | Existing bookings | Median (ms) | P95 (ms) | Max (ms) |
| --------------------- | ----: | ----------------: | ----------: | -------: | -------: |
| SQLite (in memory)    |    10 |               200 |       10.61 |    13.97 |    29.70 |
| SQLite (in memory)    |    30 |              1000 |       10.46 |    14.24 |    20.94 |
| SQLite (in memory)    |    50 |              3000 |        9.66 |    14.26 |    84.84 |
| PostgreSQL 16 (local) |    10 |               200 |       14.32 |    21.47 |    93.53 |
| PostgreSQL 16 (local) |    30 |              1000 |       12.55 |    22.56 |    80.34 |
| PostgreSQL 16 (local) |    50 |              3000 |       13.14 |    27.73 |    64.34 |

## Benchmark availability

The project targets the room availability query under 300 ms on seeded demo
data. From the repository root, with the project dependencies installed, run:

```bash
python -B src/benchmark_availability.py --seed 42 --requests 50
python -B src/benchmark_availability.py --database-url postgresql://user:pass@localhost:5432/scratch
```

Each timed request is a full `GET /api/v1/availability`: query validation, room
filters, the availability Facade combining published activities and confirmed
bookings, slot computation inside opening hours, and JSON serialisation. Both
forms are timed: the day view (`?date=`) and the free-rooms window
(`?start=&end=`). Building the dataset is outside the timed interval. A case
meets the target when its slowest request takes less than 300 ms.
`--database-url` drops and recreates every table in that database, so point it
only at a scratch database.

Sample results, 50 requests per form per case, on Linux with Python 3.12:

| Database           | Rooms | Activities | Bookings | Form   | Median (ms) | P95 (ms) | Max (ms) |
| ------------------ | ----: | ---------: | -------: | ------ | ----------: | -------: | -------: |
| SQLite (in memory) |    10 |        300 |      200 | day    |       11.03 |    38.71 |    89.94 |
| SQLite (in memory) |    10 |        300 |      200 | window |        8.89 |    30.81 |    32.98 |
| SQLite (in memory) |    30 |       1500 |     1000 | day    |       16.00 |    58.23 |    72.91 |
| SQLite (in memory) |    30 |       1500 |     1000 | window |       11.58 |    43.32 |    47.27 |
| SQLite (in memory) |    50 |       4000 |     3000 | day    |       24.31 |    72.40 |    77.13 |
| SQLite (in memory) |    50 |       4000 |     3000 | window |       14.81 |    55.27 |    64.29 |

## Double-booking race test

`tests/test_booking_race_postgres.py` sends two bookings for the same room and
time at the same moment against a real PostgreSQL and checks that exactly one is
confirmed and the second waited for the room lock. A control test removes the
lock and shows that the same race then books the room twice. CI runs both with a
PostgreSQL service; locally they are skipped unless `TEST_POSTGRES_URL` points to
a scratch PostgreSQL database (its tables are dropped).
## Design patterns

| Pattern | Where | Why |
| --- | --- | --- |
| **Factory** | `create_app(config_name)` in `src/app/__init__.py` | Builds the Flask app cleanly from `development`, `testing`, or `production` configuration classes |
| **Facade** | `AvailabilityService` in `src/app/availability/service.py` | Exposes simple queries (`is_free`, daily/window slots) over pluggable `BusySource` providers (bookings and published activities) |
| **Decorator** | `@login_required`, `@role_required` in `src/app/auth/decorators.py` | Enforces JWT verification, `token_version` revocation, and role-based access control on protected routes |
| **Chain of Responsibility** | `BookingCheck` chain (`TimeRangeCheck` → `CapacityCheck` → `RoomTypeCheck` → `EquipmentCheck` → `OverlapCheck`) in `src/app/bookings/checks.py` | Runs modular booking validation rules sequentially without monolithic conditionals |
| **Repository** | `RoomRepository`, `BookingRepository`, `ActivityRepository`, `UserRepository`, `EventRecordRepository` (`src/app/repositories/`) & `ScheduleRepository` (`src/app/ScheduleEngine/repository.py`) | Isolates all SQLAlchemy queries and idempotent upserts from routes and service logic |
| **Adapter** | `UniversityDataProvider`, `CsvActivityAdapter`, `JsonActivityAdapter` in `src/app/imports/` | Translates external CSV and JSON university timetables into one unified `ImportedActivity` schema |
| **Strategy** | `AllocationStrategy`, `GreedyAllocator` (`src/app/ScheduleEngine/allocator.py`) & modular constraint rules (`src/app/ScheduleEngine/constraints.py`) | Decouples the scheduling algorithm and constraint checks so allocators can be swapped without changing callers |
| **Observer** | `EventPublisher`, `DomainEvent` (`src/app/events/`) & listeners (`src/app/operations/listeners.py`) | Decouples booking and schedule-publishing services from side effects (in-app notifications and audit logging) |

## CI/CD pipeline

```mermaid
flowchart LR
    PR["Pull Request / Push to main"] --> CI["CI (.github/workflows/ci.yml)<br/>Ruff · Bandit · pip-audit · Secret Scan<br/>Pytest + Postgres Race Tests<br/>Next.js Lint · Typecheck · Build · Playwright"]
    CI -->|Checks fail| Block["Merge Blocked<br/>(Branch Protection)"]
    CI -->|Main push passes| CD["CD (.github/workflows/cd.yml)<br/>Docker Build & Push to GHCR<br/>(:commit-sha & :latest)"]
    CD --> Deploy["Render Auto-Deploy<br/>(render.yaml: Flask API + Next.js + Postgres)"]
    Deploy --> Monitor["Monitoring & Recovery<br/>/health · Structured JSON Logs<br/>UptimeRobot Alerts · Rollback"]
```

## Team & contributions

| Member | Part | Main features & engineering work | Design patterns |
| --- | --- | --- | --- |
| **Ilaha Algayeva** | Part A | App factory & configs, Swagger UI, Rooms & Availability APIs, availability benchmark; **PW#1** (repo setup, branch protection, Issues) & **PW#2** (Flask setup) | Factory, Facade, Repository |
| **Javid Bayramli** | Part B | JWT auth, user management & rate limiting, Bookings API & concurrency lock, booking benchmark & Postgres race tests; **PW#3** (pytest fixtures) & **PW#4** (CI & frontend checks) | Decorator, Chain of Responsibility, Repository |
| **Bahruz Hajiyev** | Part C | SQLAlchemy models, Alembic migrations, CSV/JSON sync importer, UFAZ datasets & `seed-data` CLI, E2E tests & project documentation; **PW#5** (`Dockerfile`, `docker-compose.yml`, `.env.example`) | Repository, Adapter |
| **Said Aghamaliyev** | Part D | Schedule Engine (constraint checks, `GreedyAllocator`, conflict reporting, draft/publish workflow, benchmark); **PW#6** (dedicated CD workflow publishing images to GHCR) | Strategy, Repository |
| **Teymur Alasgarov** | Part E | Domain events, in-app notifications, audit log, room utilization stats, Next.js frontend & E2E tests; **PW#7** (Render blueprint & Gunicorn) & **PW#8** (JSON logging, UptimeRobot & incident report) | Observer, Repository |

## Demo video

**Video link:** [YouTube (unlisted)](https://youtu.be/GGbdGz6OdPw) · [Google Drive backup](https://drive.google.com/drive/folders/1jdf1BfbHGp_98fbdnSpTdUVXqEFCKBej?usp=sharing) — 14:58, 1080p. Timestamps in the YouTube description are clickable.

**Team:** Ilaha Algayeva, Teymur Alasgarov, Said Aghamaliyev, Bahruz Hajiyev, Javid Bayramli

| Timestamp | PW | What is shown | Presenter |
| --- | --- | --- | --- |
| `00:00` | – | Segment 0 – Introduction: team, what the app does, CI/CD pipeline diagram | Ilaha Algayeva |
| `01:37` | PW#1 | Segment 1 – Repository tour: branches, pull requests, commit history, branch protection | Ilaha Algayeva |
| `03:17` | PW#2 | Segment 2 – Flask app running locally: migrations, seeding, static and dynamic routes, Swagger UI | Bahruz Hajiyev |
| `04:36` | PW#5 | Segment 2 – Docker: `Dockerfile`, `docker build`, `docker run` | Bahruz Hajiyev |
| `05:25` | PW#3 | Segment 3 – Tests: pytest suite, a test broken on purpose and fixed | Said Aghamaliyev |
| `06:43` | Bonus | Segment 4 – Design patterns in the code | Said Aghamaliyev |
| `07:56` | PW#4, PW#6, PW#7 | Segment 5 – Commit to production, one continuous take: PR and CI checks (`09:23`), CD publishes the image to GHCR (`10:17`), Render auto-deploys (`10:30`), change visible on the live URL (`10:46`) | Teymur Alasgarov |
| `10:58` | PW#8 | Segment 6 – Failure and recovery, one continuous take: deliberate break, Render logs, UptimeRobot alert, rollback | Javid Bayramli |
| `14:19` | – | Segment 7 – Wrap-up: who did what, lessons learned | Bahruz Hajiyev |

Segments 5 and 6 are uncut; waiting time during builds and deploys is sped up.
