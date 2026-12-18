# CivicAI

### AI-Powered Municipal Grievance Management Platform

**Connecting citizens, municipal administrators, and officers through intelligent complaint management.**

<p align="center">
  A full-stack civic technology platform for registering, classifying, routing, tracking, and resolving municipal grievances.
</p>

---

## Project Overview

CivicAI is a full-stack municipal grievance management platform designed to improve communication between citizens and municipal authorities.

The platform provides a structured complaint lifecycle supported by role-based access control, intelligent complaint classification, AI-assisted knowledge retrieval, geographic information, analytics, and notifications.

It provides three primary user experiences:

- **Citizens:** Register complaints, track progress, communicate with the system, and follow resolution updates.
- **Municipal administrators:** Manage departments, users, assignments, priorities, and complaint operations.
- **Municipal officers:** Investigate assigned complaints, update progress, and record resolutions.

CivicAI combines conventional backend engineering with AI-assisted functionality to demonstrate how modern software systems can improve municipal service workflows.

> **Project status:** Completed academic and portfolio prototype covering all 12 planned development phases. CivicAI is not affiliated with a government agency and is not an official municipal grievance service. Use fictional demonstration data only.

## Project Information

| Attribute | Details |
|---|---|
| Project | CivicAI |
| Version | 0.2.0 |
| Category | Full-stack civic technology |
| Architecture | Modular monolith |
| Backend | Python, FastAPI |
| Frontend | React, TypeScript, Vite |
| Database | SQLite and PostgreSQL |
| AI capabilities | Classification, retrieval, RAG, optional LLM generation |
| Testing | Pytest, Vitest, Testing Library |
| Deployment | Docker and Docker Compose |
| Development status | All 12 planned phases completed |

## Key Features

### 1. Complaint Management

- Citizen complaint registration.
- Unique complaint reference generation.
- Rule-based department routing.
- Complaint categorization.
- Administrator-controlled officer assignment.
- Complaint priority management.
- Officer investigation workflow.
- Complaint resolution and rejection.
- Citizen complaint closure and reopening.
- Complaint status history.
- Actor tracking for complaint updates.
- Complaint searching, filtering, and pagination.
- Geographic coordinate validation.
- Complaint ownership and resource-level authorization.
- Transaction management and rollback protection.
- Optimistic version checks prevent overlapping complaint writes from silently overwriting changes; conflicting requests return HTTP 409.

### 2. Role-Based Application

CivicAI supports three primary roles.

| Role | Main capabilities |
|---|---|
| Citizen | Register, authenticate, submit and track complaints |
| Administrator | Manage users, departments, assignments, and complaints |
| Officer | View assigned complaints, investigate, and update resolutions |

Security is enforced at both the API and resource-access levels.

### 3. Authentication and Security

- JWT-based authentication.
- Argon2id password hashing.
- Token signature verification.
- Token expiration validation.
- Database-backed role verification.
- Protected API endpoints.
- Citizen ownership restrictions.
- Officer assignment restrictions.
- Pydantic request validation.
- Environment-based secret management.
- Centralized exception handling.
- CORS configuration.
- Inactive account rejection.
- Duplicate account prevention.

### 4. Intelligent Complaint Classification

CivicAI uses a rule-first classification approach with an ML prediction fallback.

Capabilities include:

- Complaint intent identification.
- Rule-based classification.
- Machine-learning prediction fallback.
- Prediction confidence evaluation.
- Department recommendation.
- User confirmation for uncertain predictions.
- Classification support for complaint registration.

Rule-based routing and ML prediction are separate mechanisms and should not be confused with one another.

### 5. AI Knowledge Assistant and RAG

The knowledge assistant provides retrieval-based support for municipal grievance information.

Implemented capabilities include:

- Knowledge document retrieval.
- Semantic similarity-based retrieval.
- Configurable retrieval thresholds.
- Top-K passage selection.
- Retrieval-augmented response generation.
- Source validation for generated answers.
- Retrieval-only fallback.
- Optional OpenAI-compatible chat-completions integration.
- Configurable generation timeout and token limits.

External AI generation is configuration-dependent. Docker Compose disables the external AI provider by default. An API key or external model service is not included automatically.

AI-generated information is advisory and should be checked against its supporting sources.

### 6. Geographic Information

- Geographic complaint coordinates.
- Coordinate validation.
- Map-oriented complaint visualization.
- Leaflet-based map components.
- OpenStreetMap integration.
- Geographic complaint information in the frontend.

### 7. Attachments and File Management

- Complaint attachment support.
- Backend attachment storage.
- Persistent attachment storage in Docker deployments.
- Configurable attachment storage location.

### 8. Analytics and Notifications

- Complaint analytics.
- Administrative monitoring.
- In-app notifications.
- Complaint status-related updates.
- Operational health endpoints.

---

## System Architecture

CivicAI follows a modular monolith architecture with layered backend responsibilities.

The frontend communicates with a versioned REST API. Backend API routers delegate application operations to services and repositories, with SQLAlchemy managing persistence.

```text
                  CITIZEN / ADMIN / OFFICER
                            |
                            v
                 React + TypeScript Frontend
                            |
                     HTTP / JSON API
                            |
                            v
                    FastAPI Application
                            |
              +-------------+-------------+
              |             |             |
              v             v             v
          Authentication  Complaint     AI / ML
          & Authorization Management    Services
              |             |             |
              +-------------+-------------+
                            |
                            v
                      Service Layer
                            |
                            v
                   Repository Interfaces
                            |
                            v
                  Repository Implementations
                            |
                            v
                     SQLAlchemy ORM
                            |
                            v
                   SQLite / PostgreSQL
```

### Containerized Deployment Architecture

```text
                       Browser
                          |
                          v
                    Nginx Frontend
                          |
                          v
                    FastAPI Backend
                          |
                          v
                       PostgreSQL

                Alembic Migration Job
                runs before backend startup

                Persistent Docker Volumes
                - PostgreSQL data
                - Complaint attachments
```

### Architecture Characteristics

- Modular monolith rather than distributed microservices.
- Separation of API, service, repository, and persistence responsibilities.
- Versioned REST API.
- Centralized configuration and logging.
- Database migration management through Alembic.
- Role-based and resource-level authorization.
- Configurable AI provider integration.
- Containerized deployment with health checks.

---

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Backend framework | FastAPI |
| ASGI server | Uvicorn |
| Request validation | Pydantic |
| ORM | SQLAlchemy |
| Database migrations | Alembic |
| Development database | SQLite |
| Container database | PostgreSQL |
| Database driver | Psycopg |
| Authentication | PyJWT |
| Password hashing | Argon2id, pwdlib |
| Frontend library | React |
| Frontend language | TypeScript |
| Frontend build tool | Vite |
| Frontend routing | React Router |
| Maps | Leaflet, React-Leaflet |
| Map data | OpenStreetMap |
| AI/ML | PyTorch, Transformers, Sentence Transformers |
| Knowledge retrieval | Semantic retrieval and RAG |
| Testing - Backend | Pytest, FastAPI TestClient |
| Testing - Frontend | Vitest, Testing Library |
| Frontend linting | Oxlint |
| Containers | Docker, Docker Compose |
| Web server | Nginx |
| CI/CD | GitHub Actions |
| Dependency security | pip-audit and automated security checks |
| Version control | Git and GitHub |

---

## Repository Structure

```text
CivicAI/
│
├── .github/
│   └── workflows/
│       ├── ci.yml
│       ├── security.yml
│       ├── docker-validation.yml
│       └── release.yml
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── dependencies.py
│   │   │   └── v1/
│   │   │
│   │   ├── ai/
│   │   ├── core/
│   │   ├── database/
│   │   ├── knowledge/
│   │   ├── ml/
│   │   ├── models/
│   │   ├── interfaces/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   ├── scripts/
│   │   ├── services/
│   │   └── main.py
│   │
│   ├── migrations/
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── layouts/
│   │   ├── pages/
│   │   └── tests/
│   │
│   ├── public/
│   ├── package.json
│   ├── package-lock.json
│   ├── Dockerfile
│   └── vite.config.ts
│
├── docs/
│   ├── complaint-api.md
│   ├── complaint-management.md
│   ├── database-design.md
│   ├── testing.md
│   └── phase-3-release-notes.md
│
├── Dockerfile
├── compose.yaml
├── alembic.ini
├── .env.example
├── .env.docker.example
├── .gitignore
├── pytest.ini
└── README.md
```

*The structure above summarizes the main repository areas; individual files and modules may evolve.*

---

## Getting Started — Local Development

### Prerequisites

Install the following:

- Python compatible with the backend requirements.
- Node.js compatible with the frontend toolchain.
- npm.
- Git.

Docker is optional for local development and required for the containerized deployment workflow.

### 1. Clone the repository

```bash
git clone https://github.com/manjunath-novus/CivicAI.git
cd CivicAI
```

### 2. Create a Python virtual environment

Windows CMD:

```cmd
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install backend dependencies

From the repository root:

```cmd
python -m pip install -r backend\requirements.txt
```

### 4. Configure environment variables

```cmd
copy .env.example .env
```

Generate a strong JWT secret:

```cmd
python -c "import secrets; print(secrets.token_hex(32))"
```

Add the generated value to `.env`:

```env
JWT_SECRET_KEY=your_generated_secret
```

Review the other configuration values before starting the application.

**Never commit `.env` or real credentials to Git.**

### 5. Apply database migrations

```cmd
python -m alembic upgrade head
```

Verify the migration state:

```cmd
python -m alembic current
python -m alembic check
```

### 6. Start the backend

```cmd
python -m uvicorn backend.app.main:app --reload
```

### 7. Start the frontend

Open a separate terminal:

```cmd
cd frontend
npm ci
npm run dev
```

Vite displays the local frontend URL when the development server starts.

### 8. Run the production frontend build

From the frontend directory:

```cmd
npm run build
```

---

## Docker Compose Deployment

CivicAI supports a containerized deployment using PostgreSQL, FastAPI, Alembic, and Nginx.

### Container Services

| Service | Responsibility |
|---|---|
| `db` | PostgreSQL database |
| `migrate` | Applies Alembic migrations |
| `backend` | Runs the FastAPI application |
| `frontend` | Serves the production frontend through Nginx |

### 1. Configure Docker environment

From the repository root:

```cmd
copy .env.docker.example .env
```

Generate strong values for:

- `POSTGRES_PASSWORD`
- `JWT_SECRET_KEY`

Replace all placeholders in `.env`.

### 2. Start the application

```bash
docker compose up --build -d
```

### 3. Inspect container health

```bash
docker compose ps
```

### 4. Inspect application logs

```bash
docker compose logs -f
```

To inspect individual services:

```bash
docker compose logs backend
docker compose logs frontend
docker compose logs db
docker compose logs migrate
```

### 5. Access the application

Default frontend address:

```text
http://127.0.0.1:8080
```

The host port can be changed using `CIVICAI_HTTP_PORT`.

### 6. Stop the application

```bash
docker compose down
```

To remove persistent database and attachment volumes:

```bash
docker compose down -v
```

> **Warning:** The `-v` option permanently deletes the Compose-managed database and attachment data.

### Containerization Features

- PostgreSQL 17.
- Automated Alembic migration job.
- Service health checks.
- Startup dependency conditions.
- Persistent named volumes.
- Internal Docker network.
- Non-root backend runtime user.
- Nginx production frontend.
- CPU-only PyTorch installation.
- Backend and frontend container separation.

The Compose deployment disables external AI generation by default. Configure an AI provider separately if generation is required.

---

## Configuration

### Local Configuration

The `.env.example` file documents the local backend configuration.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy database connection |
| `JWT_SECRET_KEY` | JWT signing secret |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access-token lifetime |
| `CORS_ORIGINS` | Permitted frontend origins |
| `CIVICAI_AI_ENABLED` | Enable or disable AI generation |
| `CIVICAI_AI_BASE_URL` | OpenAI-compatible API base URL |
| `CIVICAI_AI_API_KEY` | External provider credential |
| `CIVICAI_AI_MODEL` | Provider model identifier |
| `CIVICAI_AI_TIMEOUT` | Provider request timeout |
| `CIVICAI_AI_MAX_TOKENS` | Maximum generation tokens |
| `CIVICAI_AI_TOP_K` | Maximum retrieved passages |
| `CIVICAI_AI_MIN_SCORE` | Retrieval similarity threshold |

The Docker environment template additionally contains:

- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `CIVICAI_HTTP_PORT`

---

## API Documentation

FastAPI generates interactive API documentation automatically.

When the backend is running:

| Resource | URL |
|---|---|
| Application | `http://127.0.0.1:8000` |
| Swagger UI | `http://127.0.0.1:8000/docs` |
| ReDoc | `http://127.0.0.1:8000/redoc` |
| OpenAPI schema | `http://127.0.0.1:8000/openapi.json` |
| Health endpoint | `/api/v1/health` |
| Readiness endpoint | `/api/v1/health/ready` |

### API Modules

The versioned API is organized around application responsibilities, including:

- Authentication.
- User management.
- Department management.
- Complaint management.
- Officer operations.
- Administrator operations.
- AI and chatbot capabilities.
- Knowledge retrieval.
- Analytics.
- Notifications.
- Health and readiness checks.

For the detailed complaint API contract, see [Complaint API Reference](docs/complaint-api.md).

---

## Complaint Lifecycle

The complaint workflow supports structured transitions between operational states.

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
    Resolved --> InProgress
    Closed --> [*]
    Rejected --> [*]
```

The backend validates permitted lifecycle transitions and records complaint status history.

The workflow provides traceability across citizen submissions, administrator actions, and officer updates.

---

## Database Design

CivicAI uses SQLAlchemy ORM and Alembic to manage relational persistence.

Supported database configurations:

- SQLite for local development.
- PostgreSQL for Docker Compose deployment.

The database layer supports:

- Relational models.
- Foreign key relationships.
- Unique constraints.
- Indexes.
- Transaction management.
- Migration versioning.
- Database-backed authorization.
- Persistent complaint attachments through separate storage.

The application includes user, department, complaint, and supporting operational data models.

For more information, see [Database Design](docs/database-design.md).

---

## Testing and Quality Assurance

Testing is performed at both backend and frontend levels.

### Backend Tests

Run the complete backend suite:

```bash
python -m pytest backend/tests -q
```

### Frontend Tests

From the `frontend` directory:

```bash
npm test
```

### Frontend Lint

```bash
npm run lint
```

### Frontend Production Build

```bash
npm run build
```

### Latest Locally Reported Verification

| Check | Reported result |
|---|---|
| Backend tests | 747 passed |
| Frontend tests | 205 passed, 16 files |
| Frontend lint | 0 errors |
| Frontend production build | Passed |

The backend test execution was previously reported as:

```text
747 passed in 263.45s
```

These are locally reported results from the development verification. GitHub Actions provides a separate CI validation process.

Passing tests do not establish complete code coverage, production readiness, or a security certification.

For additional details, see [Automated Testing Guide](docs/testing.md).

---

## Continuous Integration and Security

CivicAI uses GitHub Actions to automate quality checks.

### CI Pipeline

The CI workflow includes:

1. Backend dependency installation.
2. CPU-only PyTorch verification.
3. Dependency consistency checks.
4. Database migration validation.
5. Backend regression tests.
6. Frontend dependency installation.
7. Frontend regression tests.
8. Frontend linting.
9. Production frontend build.
10. Python dependency vulnerability auditing.
11. Docker and PostgreSQL validation.
12. A consolidated quality gate.

### Security Practices

- Dependency vulnerability auditing.
- Isolated security auditor environment.
- Generated test credentials.
- Secret masking in CI.
- Restricted GitHub Actions permissions.
- Disabled checkout credential persistence.
- Environment-based application secrets.
- Non-root backend container execution.
- Database and attachment persistence.
- Role-based authorization.
- Password hashing using Argon2id.

Automated security checks reduce risk but do not replace a comprehensive manual security assessment.

---

## Documentation

Additional technical documentation is maintained in the `docs/` directory.

| Document | Description |
|---|---|
| [Complaint Management Architecture](docs/complaint-management.md) | Complaint workflow and application design |
| [Complaint API Reference](docs/complaint-api.md) | Complaint REST API documentation |
| [Database Design](docs/database-design.md) | Relational database design |
| [Automated Testing Guide](docs/testing.md) | Test execution and verification |
| [Phase 3 Release Notes](docs/phase-3-release-notes.md) | Complaint management implementation notes |

---

## Development Roadmap — All 12 Phases

The planned development roadmap has been completed.

| Phase | Development area | Status |
|---|---|---|
| 1 | Project foundation | Completed |
| 2 | Database and authentication | Completed |
| 3 | Municipal complaint management | Completed |
| 4 | Intelligent grievance chatbot | Completed |
| 5 | Machine learning and NLP | Completed |
| 6 | React frontend development | Completed |
| 7 | Administrator and officer portals | Completed |
| 8 | Maps and image uploads | Completed |
| 9 | Advanced AI, multilingual NLP and RAG | Completed |
| 10 | Analytics and notifications | Completed |
| 11 | Testing and security | Completed |
| 12 | Deployment and documentation | Completed |

**Project milestone:** All 12 planned development phases have been completed.

---

## Engineering Highlights

CivicAI demonstrates several practical software engineering concepts:

- Modular monolith architecture.
- Layered backend design.
- Repository and service separation.
- REST API versioning.
- JWT authentication and RBAC.
- Resource-level authorization.
- SQLAlchemy and Alembic database management.
- Transactional complaint workflows.
- Rule-based and ML-assisted classification.
- Semantic knowledge retrieval.
- Retrieval-augmented generation.
- Optional external AI provider integration.
- React and TypeScript frontend development.
- Geographic data visualization.
- Automated backend and frontend testing.
- Dependency security auditing.
- Docker-based deployment.
- CI quality gates.

The project demonstrates how conventional application engineering and AI-assisted workflows can be combined in a practical civic technology application.

---

## Limitations and Responsible Use

CivicAI is an academic and portfolio prototype.

The following considerations apply:

- It is not an official municipal government service.
- It must not be used as a substitute for official emergency or grievance reporting channels.
- Demonstration data should be fictional.
- AI-generated answers and predictions may be incorrect.
- Human verification is important for consequential complaint decisions.
- External AI generation requires separate provider configuration.
- Production deployment requires appropriate HTTPS, infrastructure hardening, backup, monitoring, privacy, and operational policies.
- A successful test suite is not proof of production readiness.

---

## Future Improvements

Although the 12 planned phases are complete, possible extensions include:

- Production-grade deployment and monitoring.
- Expanded multilingual evaluation.
- Additional model evaluation and benchmarking.
- More comprehensive accessibility testing.
- Advanced operational analytics.
- External municipal system integrations.
- More extensive end-to-end testing.
- Production-grade backup and disaster recovery.

These are possible future enhancements, not unfinished items in the original 12-phase roadmap.

---

## License

No license is currently specified in this README. Check the repository's licensing status before reusing, modifying, or redistributing the project.

---

## Author and Repository

**GitHub Repository:** [manjunath-novus/CivicAI](https://github.com/manjunath-novus/CivicAI)

---

<p align="center">
  **CivicAI — Making Municipal Grievance Management Smarter, More Transparent, and More Accessible.**
</p>