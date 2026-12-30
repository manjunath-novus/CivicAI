# CivicAI

[![CivicAI CI](https://github.com/manjunath-novus/CivicAI/actions/workflows/ci.yml/badge.svg)](https://github.com/manjunath-novus/CivicAI/actions/workflows/ci.yml)

CivicAI helps residents report municipal issues and track what happens next. Administrators assign cases to officers, officers record their findings, and residents can close a resolved complaint or reopen it for further work.

Built with **FastAPI, SQLAlchemy, React, and TypeScript**. Docker Compose runs PostgreSQL 17. Local development supports SQLite.

> Academic prototype · Use fictional data only. For real complaints or emergencies, use official reporting channels.

## How CivicAI handles complaint updates

- **Access control.** The API checks the user's role against the database. Residents can access their own complaints, and officers can work on cases assigned to them.
- **Concurrent edits.** If two updates compete for the same complaint version, the API returns `409 Conflict` for the stale write. The second editor can reload the complaint and review the change before trying again.
- **Status history.** The backend validates each transition and records who made the change. Failed transactions roll back.

## Run with Docker Compose

With Git and Docker Compose installed, clone the repository and open its root directory.

```sh
git clone https://github.com/manjunath-novus/CivicAI.git
cd CivicAI
```

Copy `.env.docker.example` to `.env`. If you already have a local `.env`, save it separately before switching configurations.

| Shell | Command |
| --- | --- |
| Windows PowerShell | `Copy-Item .env.docker.example .env` |
| Windows Command Prompt | `copy .env.docker.example .env` |
| macOS or Linux | `cp .env.docker.example .env` |

Replace the placeholders in `.env`. Set separate random values for `POSTGRES_PASSWORD` and `JWT_SECRET_KEY`. Keep credentials out of Git.

```sh
docker compose up --build -d
docker compose ps -a
```

The `migrate` service applies Alembic migrations before the backend starts. It should exit with code 0. Once the application is running, open [CivicAI](http://127.0.0.1:8080). Set `CIVICAI_HTTP_PORT` to change the host port.

- Inspect startup problems with `docker compose logs migrate backend db frontend`.
- Stop the application with `docker compose down`. Named volumes retain the database and uploaded attachments. Adding `-v` deletes that data.

## Complaint lifecycle

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Assigned
    Pending --> Rejected
    Assigned --> InProgress
    Assigned --> Rejected
    InProgress --> Resolved
    InProgress --> Rejected
    Resolved --> Closed
    Resolved --> InProgress : Reopen
    Closed --> [*]
    Rejected --> [*]
```

For example, a resident reports a broken streetlight, attaches a photo, and marks its location. An administrator assigns the complaint to an officer. If the officer marks it resolved but the light still fails, the resident can reopen the case. The original report and status history stay together.

See the [complaint workflow](docs/complaint-management.md) and [REST API reference](docs/complaint-api.md) for details.

## Architecture

CivicAI is a modular monolith. FastAPI routers expose the versioned API, services enforce workflow rules, and repositories handle persistence through SQLAlchemy.

```mermaid
flowchart TD
    UI["React and TypeScript"] -->|HTTP / JSON| API["FastAPI routers"]
    API --> Auth["Authentication and access checks"]
    API --> Cases["Complaint services"]
    API --> Help["Knowledge assistant"]
    Cases --> Classify["Rules and ML classification"]
    Cases --> Repo["SQLAlchemy repositories"]
    Repo --> DB["PostgreSQL or SQLite"]
    Help --> Search["Semantic retrieval"]
    Search -->|Optional| LLM["External language model"]
```

| Area | Implementation |
| --- | --- |
| Authentication | JWTs, Argon2id password hashing, account and role checks |
| Case management | Priorities, assignment, search, filters, pagination, notifications, and analytics |
| Location and files | Coordinate validation, Leaflet maps with OpenStreetMap, and persistent attachment storage |
| Deployment | Nginx serves the frontend. Uvicorn runs FastAPI. Alembic manages schema changes. |

### Classification and knowledge retrieval

**Complaint classification** starts with rules and falls back to a machine learning prediction when needed. Uncertain predictions can prompt the resident for confirmation. Separate routing rules determine the department.

**The knowledge assistant** retrieves relevant passages using semantic similarity. Docker Compose disables external generation by default, so the assistant can return retrieved information without a model API key. With an OpenAI-compatible provider configured, it can generate answers from those passages. Check generated answers against their sources.

<details>
<summary>Configuration reference</summary>

Use [the local template](.env.example) or [the Docker template](.env.docker.example) for the chosen setup.

| Variables | Purpose |
| --- | --- |
| `DATABASE_URL` | SQLAlchemy connection string |
| `JWT_SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES` | Token signing and lifetime |
| `CORS_ORIGINS` | Allowed frontend origins |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Compose database settings |
| `CIVICAI_HTTP_PORT` | Compose frontend port |
| `CIVICAI_AI_ENABLED`, `CIVICAI_AI_BASE_URL`, `CIVICAI_AI_API_KEY`, `CIVICAI_AI_MODEL` | Optional generation provider |
| `CIVICAI_AI_TIMEOUT`, `CIVICAI_AI_MAX_TOKENS` | Generation limits |
| `CIVICAI_AI_TOP_K`, `CIVICAI_AI_MIN_SCORE` | Number of retrieved passages and similarity threshold |

</details>

## Local development

Use Python 3.15, Node.js 26, and npm to match the CI and container build runtimes. Start in the repository root with a fresh local configuration. If switching Python versions, create a new virtual environment rather than reusing one created with a different interpreter.

### Backend

Create the environment with `python -m venv .venv`. On systems where Python is installed as `python3`, use `python3 -m venv .venv`.

| Shell | Activate | Create local configuration |
| --- | --- | --- |
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` | `Copy-Item .env.example .env` |
| Windows Command Prompt | `.venv\Scripts\activate.bat` | `copy .env.example .env` |
| macOS or Linux | `source .venv/bin/activate` | `cp .env.example .env` |

Install the dependencies and generate a signing secret.

```sh
python -m pip install -r backend/requirements.txt
python -c "import secrets; print(secrets.token_hex(32))"
```

Set `JWT_SECRET_KEY` in `.env` to the generated value. Review `DATABASE_URL` before applying migrations.

```sh
python -m alembic upgrade head
python -m uvicorn backend.app.main:app --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs) to explore the API. Check [health](http://127.0.0.1:8000/api/v1/health) and [readiness](http://127.0.0.1:8000/api/v1/health/ready) directly on the local backend.

### Frontend

In a second terminal, start from the repository root and open the URL that Vite prints.

```sh
cd frontend
npm ci
npm run dev
```

## Tests and continuous integration

Run these checks after installing the local dependencies. Use the activated Python environment for backend commands.

| Check | Directory | Command |
| --- | --- | --- |
| Backend tests | Repository root | `python -m pytest backend/tests -q` |
| Migration state | Repository root | `python -m alembic current` |
| Schema changes | Repository root | `python -m alembic check` |
| Frontend tests | `frontend/` | `npm test` |
| Frontend lint | `frontend/` | `npm run lint` |
| Frontend build | `frontend/` | `npm run build` |

[GitHub Actions](https://github.com/manjunath-novus/CivicAI/actions) runs automated checks for the backend, frontend, database migrations, dependencies, and Docker setup.

## Further reading

- [Database design](docs/database-design.md)
- [Automated testing guide](docs/testing.md)
- [Complaint management release notes](docs/phase-3-release-notes.md)
