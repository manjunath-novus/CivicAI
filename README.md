# CivicAI

## AI-Powered Municipal Grievance Management System

Connecting citizens and municipal authorities through intelligent complaint management.

## Project Overview

CivicAI is a full-stack civic technology platform under development that aims to simplify municipal complaint registration, classification, tracking and resolution using artificial intelligence and modern web technologies.

The system is designed to provide separate portals for citizens, municipal officers and administrators.

CivicAI is an academic and portfolio prototype. It is not affiliated with an official government grievance management service.

## Current Version

Version: 0.2.0

Development stage: Phase 2 — Database and Authentication

## Implemented Features

### Backend Foundation

- FastAPI application architecture
- Versioned REST APIs
- Environment-based configuration
- Centralized logging
- Centralized exception handling
- CORS middleware
- OpenAPI documentation
- Swagger UI and ReDoc

### Database Management

- SQLAlchemy ORM
- SQLite development database
- Alembic database migrations
- User and department models
- Database relationships
- Unique constraints and indexes
- Foreign key enforcement
- Eight default municipal departments

### Authentication and Security

- Citizen registration
- Administrator creation utility
- Municipal officer account creation
- Argon2id password hashing
- JWT access tokens
- Token expiration validation
- Token signature verification
- Role-based access control
- Duplicate account prevention
- Inactive account rejection
- Pydantic input validation
- Protected API endpoints

### Administrator Functionality

- Administrator login
- Basic administrator dashboard endpoint
- Paginated user listing
- Department creation
- Officer account creation

### Officer Functionality

- Officer login
- Department assignment
- Basic protected officer dashboard endpoint

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Backend framework | FastAPI |
| ASGI server | Uvicorn |
| ORM | SQLAlchemy |
| Development database | SQLite |
| Database migrations | Alembic |
| Input validation | Pydantic |
| Authentication | PyJWT |
| Password security | Argon2id and pwdlib |
| Automated testing | Pytest |
| Version control | Git |
| API documentation | Swagger UI and ReDoc |

PostgreSQL support is planned for deployment and has not yet been integration-tested.

## System Architecture

CivicAI follows a modular monolith architecture with a layered backend.

```text
Client
    |
REST API Layer
    |
Authentication and Authorization
    |
Service Layer
    |
Repository Interfaces
    |
Repository Implementations
    |
SQLAlchemy ORM
    |
Database
```

## Project Structure

```text
CivicAI/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── dependencies.py
│   │   │   └── v1/
│   │   │       ├── admin.py
│   │   │       ├── auth.py
│   │   │       ├── departments.py
│   │   │       ├── health.py
│   │   │       ├── officers.py
│   │   │       └── router.py
│   │   ├── core/
│   │   ├── database/
│   │   ├── interfaces/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   ├── scripts/
│   │   ├── services/
│   │   └── main.py
│   ├── migrations/
│   │   └── versions/
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_auth.py
│   │   └── test_health.py
│   └── requirements.txt
├── .env.example
├── .gitignore
├── alembic.ini
├── pytest.ini
└── README.md
```

## Installation

The backend has been tested using Python 3.14.5 on Windows.

### 1. Create a virtual environment

```cmd
python -m venv .venv
```

### 2. Activate the virtual environment

```cmd
.venv\Scripts\activate
```

### 3. Install dependencies

```cmd
python -m pip install -r backend\requirements.txt
```

### 4. Configure environment variables

```cmd
copy .env.example .env
```

Generate a secure JWT secret:

```cmd
python -c "import secrets; print(secrets.token_hex(32))"
```

Open `.env` and assign the generated value to `JWT_SECRET_KEY`.

Never commit the actual `.env` file to version control.

### 5. Apply database migrations

```cmd
python -m alembic upgrade head
```

Verify migration consistency:

```cmd
python -m alembic current
python -m alembic check
```

### 6. Create an administrator

```cmd
python -m backend.app.scripts.create_admin
```

Enter the requested administrator details and choose a strong password.

### 7. Start the application

```cmd
python -m uvicorn backend.app.main:app --reload
```

## Application URLs

| Resource | URL |
|---|---|
| Application | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| Health API | http://127.0.0.1:8000/api/v1/health |
| OpenAPI schema | http://127.0.0.1:8000/openapi.json |

## REST API Endpoints

| Method | Endpoint | Access |
|---|---|---|
| GET | / | Public |
| GET | /api/v1/health | Public |
| GET | /api/v1/info | Public |
| POST | /api/v1/auth/register | Public |
| POST | /api/v1/auth/login | Public |
| GET | /api/v1/auth/me | Authenticated |
| GET | /api/v1/departments | Authenticated |
| GET | /api/v1/admin/dashboard | Administrator |
| GET | /api/v1/admin/users | Administrator |
| POST | /api/v1/admin/departments | Administrator |
| POST | /api/v1/admin/officers | Administrator |
| GET | /api/v1/officers/dashboard | Officer |

## User Roles

### Citizen

- Register and authenticate
- Retrieve personal profile
- View municipal departments

### Administrator

- Authenticate securely
- Access administrator endpoints
- View registered users
- Create departments
- Create officer accounts

### Officer

- Authenticate securely
- Access officer endpoints
- Retrieve assigned department information through profile and dashboard responses

## Default Municipal Departments

1. Road Maintenance
2. Solid Waste Management
3. Electrical
4. Water Supply
5. Drainage
6. Health and Sanitation
7. Public Works
8. General Administration

## Database Schema

The currently implemented application models are:

- User
- Department

Alembic manages database schema revisions.

Database constraints enforce unique email addresses, unique phone numbers, valid user roles and officer department assignments.

## Automated Testing

Run all automated tests:

```cmd
python -m pytest
```

Run authentication tests:

```cmd
python -m pytest backend/tests/test_auth.py -v
```

Run backend foundation tests:

```cmd
python -m pytest backend/tests/test_health.py -v
```

### Verified Test Results

As of December 14, 2026:

| Test category | Passed |
|---|---:|
| Backend foundation | 9 |
| Password security | 2 |
| Citizen registration | 8 |
| Login authentication | 3 |
| JWT authentication | 4 |
| Administrator authorization | 3 |
| Department management | 3 |
| Officer management | 4 |
| Database security | 2 |
| Total | 38 |

Latest verified execution:

```text
38 passed in 7.57s
```

Test pass rate: 100%.

Authentication integration tests use isolated temporary SQLite databases and FastAPI dependency overrides.

Test pass rate does not represent source code coverage.

## Development Roadmap

- [x] Phase 1 — Project foundation
- [x] Phase 2 — Database and authentication
- [ ] Phase 3 — Complaint management
- [ ] Phase 4 — Intelligent chatbot
- [ ] Phase 5 — Machine learning and NLP
- [ ] Phase 6 — React frontend development
- [ ] Phase 7 — Administrator and officer portals
- [ ] Phase 8 — Maps and image uploads
- [ ] Phase 9 — Advanced AI, multilingual NLP and RAG
- [ ] Phase 10 — Analytics and notifications
- [ ] Phase 11 — Testing and security
- [ ] Phase 12 — Deployment and documentation

## Planned AI Features

- Natural language complaint registration
- Intent recognition
- Automatic complaint classification
- Department assignment
- Priority prediction
- Sentiment analysis
- Semantic duplicate detection
- Multilingual assistance in English, Kannada and Hindi
- Retrieval-augmented generation
- Explainable predictions
- Human-in-the-loop feedback

These AI features are planned and have not yet been implemented.

## Planned Frontend

- React
- TypeScript
- Tailwind CSS
- Leaflet
- OpenStreetMap
- Citizen portal
- Administrator portal
- Officer portal
- Complaint analytics dashboard

## Security and Privacy

- Passwords are stored as Argon2id hashes.
- JWT access tokens expire according to application configuration.
- Protected endpoints enforce database-backed user roles.
- Public registration cannot assign privileged user roles.
- Secrets are loaded from environment variables.
- Local database files and environment secrets are excluded from Git.

Production security features such as rate limiting, password recovery, refresh token management, token revocation, HTTPS and email verification remain pending.

Use fictional demonstration data only.

## Project Status

CivicAI is under active development.

The backend foundation, database management and authentication functionality have been implemented and tested.

The next major development phase is municipal complaint management.

---

## Phase 3 — Municipal Complaint Management

CivicAI provides a role-based municipal grievance management
system that connects citizens, administrators and municipal
officers through a structured complaint lifecycle.

### Implemented Features

- Authenticated municipal complaint registration.
- Unique complaint tracking references.
- Rule-based department routing.
- Administrator-controlled officer assignment.
- Complaint priority management.
- Officer investigation and resolution workflows.
- Citizen complaint closure and reopening.
- Complaint status history and actor tracking.
- Complaint searching, filtering and pagination.
- Geographic coordinate validation.
- Role-based and resource-level authorization.
- Transaction rollback and data consistency protection.
- Automated API integration and regression testing.

### Complaint Lifecycle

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

### Complaint API Overview

| Module | Endpoints |
|---|---:|
| Citizen Complaint APIs | 6 |
| Administrator Complaint APIs | 6 |
| Municipal Officer Complaint APIs | 4 |
| Total Complaint APIs | 16 |

### Documentation

- [Complaint Management Architecture](docs/complaint-management.md)
- [Complaint REST API Reference](docs/complaint-api.md)
- [Database Design](docs/database-design.md)
- [Automated Testing Guide](docs/testing.md)
- [Phase 3 Release Notes](docs/phase-3-release-notes.md)

### Run Automated Tests

```bash
python -m pytest
```

Run end-to-end complaint integration tests:

```bash
python -m pytest backend/tests/test_complaint_e2e.py -v
```

Run security and reliability tests:

```bash
python -m pytest backend/tests/test_complaint_reliability.py -v
```

### Current Development Status

- Phase 1: Project Foundation — Completed
- Phase 2: Database and Authentication — Completed
- Phase 3: Complaint Management — Completed
- Phase 4: Intelligent Grievance Chatbot — Upcoming

CivicAI is currently an educational municipal grievance
management prototype. Demonstration accounts and complaints
use fictional data. It is not an official municipal service.
