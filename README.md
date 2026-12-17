# CivicAI

**AI-assisted municipal grievance management platform**

CivicAI is a full-stack civic technology prototype for registering, routing, tracking and resolving municipal complaints. It provides separate experiences for citizens, municipal administrators and officers, with supporting analytics, notifications and knowledge-assistant functionality.

> **Project status:** Academic and portfolio prototype. CivicAI is not affiliated with a government agency and is not an official municipal grievance service. Use fictional demonstration data only.

## Features

### Complaint management

- Citizen complaint registration and tracking.
- Unique complaint reference generation.
- Rule-based department routing.
- Administrator-controlled officer assignment and priority updates.
- Officer investigation and resolution workflow.
- Complaint status history and lifecycle validation.
- Citizen ownership and officer-assignment access restrictions.
- Complaint filtering, searching and pagination.

### Role-based application

- Citizen registration, authentication and complaint portal.
- Administrator dashboard, user and department management.
- Officer dashboard and assigned complaint workflow.
- Protected frontend routes and backend authorization.

### AI and knowledge capabilities

- Rule-first complaint intent handling with an ML prediction fallback.
- Prediction confidence checks and user confirmation.
- Knowledge retrieval and a retrieval-augmented assistant.
- Optional OpenAI-compatible chat-completions provider.
- Retrieval-only fallback when generation is disabled or unavailable.
- Source validation for generated answers.

AI features are configuration-dependent. The Docker Compose configuration disables the external AI provider by default. Do not assume that an AI provider or API key is included.

### Supporting capabilities

- Complaint attachment storage.
- Complaint analytics.
- In-app notifications.
- Geographic complaint information and map-oriented frontend components.
- Operational health endpoints.

## Architecture

CivicAI uses a modular monolith architecture.

```text
React + TypeScript frontend
          |
          | HTTP / JSON
          v
FastAPI application
          |
          +-- Authentication and authorization
          +-- Complaint and department APIs
          +-- Chatbot, prediction and knowledge APIs
          +-- Analytics, notifications and attachments
          |
          v
Service and repository layers
          |
          v
SQLAlchemy ORM
          |
          v
SQLite (local default) / PostgreSQL (Docker Compose)
```

The containerized deployment uses:

- PostgreSQL 17 for relational persistence.
- An Alembic migration job before backend startup.
- FastAPI for the backend API.
- Nginx to serve the production frontend build.
- Named volumes for database and attachment persistence.
- Container health checks and an internal application network.

## Technology stack

| Area             | Technologies                                                                            |
| ---------------- | --------------------------------------------------------------------------------------- |
| Backend          | Python, FastAPI, Pydantic, Uvicorn                                                      |
| Persistence      | SQLAlchemy, Alembic, SQLite, PostgreSQL                                                 |
| Authentication   | JWT, Argon2id password hashing                                                          |
| Frontend         | React, TypeScript, Vite                                                                 |
| Routing and maps | React Router, Leaflet, React-Leaflet                                                    |
| AI / ML          | Retrieval pipeline, sentence-transformers, PyTorch, optional OpenAI-compatible provider |
| Testing          | Pytest, FastAPI TestClient, Vitest, Testing Library                                     |
| Containers       | Docker, Docker Compose, Nginx                                                           |
| CI and security  | GitHub Actions and automated security scanning                                          |

## Repository layout

```text
CivicAI/
├── .github/workflows/       # CI, security, Docker and release workflows
├── backend/
│   ├── app/
│   │   ├── api/             # Versioned API routers
│   │   ├── ai/              # AI provider integration
│   │   ├── core/            # Configuration, security and logging
│   │   ├── knowledge/       # Knowledge retrieval
│   │   ├── ml/              # Prediction and classification
│   │   ├── models/          # SQLAlchemy models
│   │   ├── repositories/    # Persistence operations
│   │   ├── schemas/         # Request and response schemas
│   │   └── services/        # Application business logic
│   ├── migrations/          # Alembic migrations
│   ├── tests/               # Backend test suite
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── layouts/
│   │   ├── pages/
│   │   └── tests/
│   └── package.json
├── docs/
├── Dockerfile
├── compose.yaml
├── .env.example
└── .env.docker.example
```

## Local development

### Prerequisites

- Python version compatible with the backend requirements.
- Node.js compatible with the frontend toolchain.
- npm.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/manjunath-novus/CivicAI.git
cd CivicAI
```

### 2. Configure the backend

Create and activate a virtual environment:

```bash
python -m venv .venv
```

Windows CMD:

```cmd
.venv\Scripts\activate
```

Install backend dependencies:

```bash
python -m pip install -r backend/requirements.txt
```

Create the local environment file:

Windows CMD:

```cmd
copy .env.example .env
```

Generate a strong JWT secret:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Set the generated value as `JWT_SECRET_KEY` in `.env`. Keep `.env` private and never commit it.

The example configuration uses SQLite for local development. Review the environment variables before starting the application.

### 3. Run database migrations

```bash
python -m alembic upgrade head
```

Check the current migration revision:

```bash
python -m alembic current
```

### 4. Start the backend

```bash
python -m uvicorn backend.app.main:app --reload
```

Backend API documentation:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- OpenAPI schema: `http://127.0.0.1:8000/openapi.json`

### 5. Start the frontend

Open another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Vite prints the local frontend URL when the development server starts.

For a production frontend build:

```bash
npm run build
```

## Docker Compose

Docker Compose runs the PostgreSQL database, migration job, backend and Nginx frontend.

Create the Compose environment file:

Windows CMD:

```cmd
copy .env.docker.example .env
```

Replace the placeholder PostgreSQL password and JWT secret with strong generated values. Do not use the example placeholders in a real deployment.

Start the stack:

```bash
docker compose up --build -d
```

Inspect service status:

```bash
docker compose ps
```

Inspect logs:

```bash
docker compose logs -f
```

The frontend is published on `http://127.0.0.1:8080` by default. The host port can be changed using `CIVICAI_HTTP_PORT`.

Stop the stack:

```bash
docker compose down
```

To remove the persistent database and attachment volumes as well:

```bash
docker compose down -v
```

**Warning:** `docker compose down -v` permanently deletes the Compose-managed database and attachment data.

The Compose configuration sets `CIVICAI_AI_ENABLED=false`. Configure and validate an AI provider separately if you intend to enable external generation.

## Configuration

The local `.env.example` documents the application configuration, including:

| Variable                      | Purpose                                                     |
| ----------------------------- | ----------------------------------------------------------- |
| `DATABASE_URL`                | SQLAlchemy database connection                              |
| `JWT_SECRET_KEY`              | JWT signing secret                                          |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access-token lifetime                                       |
| `CORS_ORIGINS`                | Allowed frontend origins                                    |
| `CIVICAI_AI_ENABLED`          | Enable or disable AI generation                             |
| `CIVICAI_AI_BASE_URL`         | OpenAI-compatible provider base URL                         |
| `CIVICAI_AI_API_KEY`          | Optional provider credential, required for remote providers |
| `CIVICAI_AI_MODEL`            | Provider model identifier                                   |
| `CIVICAI_AI_TIMEOUT`          | Provider request timeout                                    |
| `CIVICAI_AI_MAX_TOKENS`       | Completion token limit                                      |
| `CIVICAI_AI_TOP_K`            | Maximum retrieved passages                                  |
| `CIVICAI_AI_MIN_SCORE`        | Retrieval similarity threshold                              |

The Docker environment template contains the PostgreSQL credentials, JWT secret and frontend host port.

## Testing and quality checks

### Backend

From the repository root:

```bash
python -m pytest backend/tests -q
```

### Frontend

From the `frontend` directory:

```bash
npm test
npm run lint
npm run build
```

### Latest locally reported verification

| Check                     | Result               |
| ------------------------- | -------------------- |
| Backend tests             | 747 passed           |
| Frontend tests            | 205 passed, 16 files |
| Frontend lint             | 0 errors             |
| Frontend production build | Passed               |

The backend result was reported as `747 passed in 263.45s`. Frontend checks were reported as successful; no frontend test count is stated here.

Passing tests do not establish complete code coverage, production readiness or a security certification.

## API documentation

The backend exposes its generated OpenAPI documentation at `/docs` when running locally.

Additional project documentation:

- [Complaint API reference](docs/complaint-api.md)
- [Complaint management architecture](docs/complaint-management.md)
- [Database design](docs/database-design.md)
- [Automated testing guide](docs/testing.md)
- [Phase 3 release notes](docs/phase-3-release-notes.md)

## Security and limitations

- Use strong, unique secrets outside local development.
- Do not commit `.env` files, credentials, private keys or real citizen data.
- Use fictional demonstration data.
- Review CORS, network exposure, HTTPS, backups and access policies before any deployment.
- AI output should be treated as advisory and checked against retrieved source material.
- Rule-based department routing is distinct from machine-learning classification.
- A passing test suite is not a substitute for a production security review.

CivicAI is an educational prototype, not a replacement for official municipal reporting channels.

## License

No license is specified in this README. Check the repository's licensing status before reusing or redistributing the project.
