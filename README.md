# SprintTrack: Requirements, Sprints and Tests Tracker

[![CI](https://github.com/esoyek/term-project/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/esoyek/term-project/actions/workflows/ci.yml)

**Live app (VibeHub):** https://term-project.okan-uni.atptech.services

CENG413 term project. The project manager (PM), the business analyst (BA) and the QA analyst look at the same picture:
**epic → requirement → test case → step → result**. When QA enters a result, the requirement and the sprint board update right away.

> The user interface is in Turkish. This document, the code structure and the tests are described in English.

## Features

| Block | What is included |
|---|---|
| Project and epic (FR-01–04) | Create / edit / archive a project (and unarchive it); epics with priority |
| Requirements (FR-05–08) | Functional / non-functional requirements under an epic, acceptance criteria; filter by epic, type, status and text; linked tests with their latest results |
| Test cases (FR-09–13) | Test cases linked to a requirement, ordered steps (add / edit / delete), copy a test case |
| Sprint (FR-14–17) | Create / edit a sprint, add / remove requirements, states: Planned → Active → Completed |
| Execution and live status (FR-18–24) | Passed / Failed per step with notes, derived test and requirement status, a sprint board that refreshes itself every 5 seconds, run history and a run detail page |
| Roles and permissions (optional, slide 7) | Login / signup, a role per project (PM, Business Analyst, QA), **403** for actions that are not allowed, the user who ran each test is saved |

### Status rules (`tracker/status.py`)

| If… | …then |
|---|---|
| Any step of a test failed | Test: **failed** |
| All steps passed | Test: **passed** |
| A step has no result yet | Test: **not_run** |
| All tests of a requirement passed | Requirement: **verified** |
| Any test of a requirement failed | Requirement: **failed** |
| Some tests have not run yet | Requirement: **waiting** |

The overall status of a requirement uses the **latest** run of each test case. The sprint board looks only at the runs in that sprint.

The rules are pure functions (no database), and `tracker/tests.py` has one unit test for each row of this table.

## Roles and permissions

Without login, only the login / signup pages and the health checks are open. The user who creates a project is its PM. The PM adds registered users with a role on the **Members** (Üyeler) page.

| Action | PM | Business Analyst | QA |
|---|:-:|:-:|:-:|
| View everything in the project | ✅ | ✅ | ✅ |
| Edit / archive the project, members, epics, sprints | ✅ | ❌ | ❌ |
| Add / edit / **delete** requirements | ✅ | ✅ | ❌ |
| Test cases, steps, copy | ✅ | ❌ | ✅ |
| Run tests | ✅ | ❌ | ✅ |

The check is done on the server (`tracker/permissions.py`). Buttons the user may not use are hidden, but if the request is sent directly, the server still returns **403**. A user who is not a member cannot see the project. The last PM of a project cannot be removed or demoted.

## Run locally

Requirement: Python 3.12.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # change the SECRET_KEY value
python manage.py migrate
python manage.py runserver
```

If `DATABASE_URL` is empty, SQLite is used. App: http://127.0.0.1:8000. Health checks: `/healthz` (liveness), `/readyz` (readiness, also checks the database), `/health/` (same as readyz).

### With Docker (including PostgreSQL)

```bash
cp .env.example .env
docker compose up --build
```

### Tests and security checks

```bash
python manage.py test
bandit -r tracker config -ll
pip-audit -r requirements.txt --strict
```

## Environment variables

| Variable | Description |
|---|---|
| `SECRET_KEY` | **Required** when DEBUG=False. A long random value; set it as a secret on VibeHub. |
| `DEBUG` | `False` in production. |
| `ALLOWED_HOSTS` | Comma-separated host names, for example the app address on VibeHub. |
| `CSRF_TRUSTED_ORIGINS` | Full address with `https://`; needed for forms behind HTTPS. |
| `DATABASE_URL` | VibeHub database connection (`postgres://...`). |
| `WEB_CONCURRENCY` | Number of gunicorn workers (default 2). |
| `LOG_LEVEL` | Default `INFO`. |

No key or password is written in the code or the repository; `.env` files are in `.gitignore`.

## How the engineering rules are met

| Rule | Where |
|---|---|
| Stateless app, data in a VibeHub database | All data is in the database connected with `DATABASE_URL`; static files are inside the image (WhiteNoise); the container can run with a read-only file system |
| Non-root user, pinned base image | `Dockerfile`: `python:3.12.16-slim-trixie`, `USER 10001`; system packages are updated during the build and pip is removed from the runtime image |
| Keys and settings from environment variables | `config/settings.py` (`python-decouple`); secret scanning with gitleaks in CI |
| Health endpoint and resource limits | `/healthz` (liveness), `/readyz` (also checks the database, returns 503 if it is down); Docker `HEALTHCHECK`; CPU / memory limits in `docker-compose.yml` and on VibeHub |
| Unit tests and a pipeline with a security check | `tracker/tests.py`: 58 tests (including one test for each rule on slide 6). `.github/workflows/ci.yml`: migration check, tests, bandit, pip-audit, gitleaks, Docker build + `/health/` smoke test. VibeHub build scans (SCA, SAST, secret and image scan): **0 findings** (2026-12-14) |
| README and AI use log | This file and [`AI_LOG.md`](AI_LOG.md): first version with ChatGPT, finished with Claude Code; each row has the tool, the task, what we changed and the AI's mistake |

## "Assess my project" review (2026-12-08)

The project was reviewed for security, resource use and scaling with VibeHub's `brownfield-assess`, `brownfield-ready-check` and `develop-engineering-practices` guides.

| Finding | What we did |
|---|---|
| Migrations at startup: 2+ pods starting at the same time could conflict | `manage.py migrate_safe`: one pod runs the migrations under a PostgreSQL advisory lock, the others wait |
| One query per row on list pages (N+1); unlimited lists | Counts in one query (`annotate`); the requirement list is paginated (50 per page). The number of queries per page does not grow with the data (fixed by tests) |
| Bootstrap was loaded from a third-party CDN without an integrity check | Bootstrap and the icons are served by the app itself (`tracker/static/tracker/vendor/`) |
| No permission check on write actions | Closed: login required, a role per project, 403 on the server (see "Roles and permissions") |

Note: HTTPS redirection and HSTS are handled by the VibeHub ingress; the app trusts the `X-Forwarded-Proto` header.

## Deploy on VibeHub

1. Open the project on VibeHub; enter the environment variables (table above) as secrets / configmaps.
2. Connect the database and provide `DATABASE_URL`.
3. Build from this repository and publish a release. At startup the container runs `migrate_safe` (locked migrations), then starts gunicorn on port 8000.
4. Health check paths: liveness `/healthz`, readiness `/readyz` (VibeHub defaults).
5. Close the security findings on the "Packages" page (especially critical / high). If a fix is published for an OS package, change `OS_PATCH_DATE` in the `Dockerfile` so the build does not reuse the cached layer.

## Demo scenario

0. Sign up / log in (`/accounts/signup/`).
1. Create a project (the creator becomes PM) → add an epic → write a requirement → add a test case with two steps.
2. Create a sprint, add the requirement to it, start the sprint, open the **Sprint Board**.
3. In another tab, click **Çalıştır** (Run), mark one step as **Failed** and save.
4. Show that the board in the first tab turns red without a page reload (within 5 seconds).
5. Roles: as a QA user there is no "Sil" (Delete) button on the requirement page; if the request is sent directly, the server returns 403.
