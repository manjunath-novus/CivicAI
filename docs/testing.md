# CivicAI Automated Testing Guide

## 1. Testing Strategy

CivicAI uses automated testing to verify application behavior, business logic, security restrictions and database integrity.

The testing strategy includes:

- Unit testing.
- Repository integration testing.
- Schema validation testing.
- Service integration testing.
- HTTP API integration testing.
- End-to-end workflow testing.
- Database migration testing.
- Security and reliability testing.

## 2. Testing Technologies

### Backend

- Pytest
- FastAPI TestClient
- SQLAlchemy
- Temporary SQLite databases
- Pytest fixtures
- Parameterized tests
- Monkeypatch-based fault injection

### Frontend

- Vitest
- React Testing Library
- npm scripts
- Oxlint

## 3. Running Backend Tests

From the project root, with the Python virtual environment active:

Run the complete backend test suite:

```bash
python -m pytest
```

Run with verbose output:

```bash
python -m pytest -v
```

No running Uvicorn server is required for the in-process API integration tests.

### Latest Recorded Backend Result

The latest reported local backend regression run completed with:

```text
747 passed in 263.45s
```

This is a recorded local result, not a guarantee that every subsequent code change has been tested. Run the suite again after making changes to confirm the current result.

## 4. Running Individual Backend Test Suites

### Citizen APIs

```bash
python -m pytest backend/tests/test_citizen_complaint_api.py -v
```

### Administrator APIs

```bash
python -m pytest backend/tests/test_admin_complaint_api.py -v
```

### Municipal Officer APIs

```bash
python -m pytest backend/tests/test_officer_complaint_api.py -v
```

### End-to-End Complaint Integration

```bash
python -m pytest backend/tests/test_complaint_e2e.py -v
```

### Complaint Reliability

```bash
python -m pytest backend/tests/test_complaint_reliability.py -v
```

### Database Migrations

```bash
python -m pytest backend/tests/test_complaint_migrations.py -v
```

## 5. Running Frontend Checks

Open a terminal in the frontend directory:

```bash
cd frontend
```

Install the exact dependencies recorded in the lockfile:

```bash
npm ci
```

Run frontend tests:

```bash
npm test
```

Run lint checks:

```bash
npm run lint
```

Create a production build:

```bash
npm run build
```

The frontend test, lint and production-build checks have been reported as passing in the project's local verification. No frontend test count is published here because a current, independently verified count is not recorded in this guide.

## 6. Debugging Backend Test Failures

Stop at the first failure:

```bash
python -m pytest -x -v --tb=short
```

Display collected tests:

```bash
python -m pytest --collect-only -q
```

Run tests matching a keyword:

```bash
python -m pytest -k "rolls_back" -v
```

## 7. Test Isolation

Complaint integration tests use temporary databases provided by shared pytest fixtures.

Tests create fictional accounts and complaint records.

The development database is not intended to be modified by these automated integration tests.

## 8. End-to-End Complaint Workflow

Automated tests verify the following workflow:

1. Register and authenticate a citizen.
2. Submit a municipal complaint.
3. Authenticate an administrator.
4. Assign an eligible municipal officer.
5. Update complaint priority.
6. Authenticate the assigned officer.
7. Start investigation.
8. Resolve the complaint.
9. Close the complaint as its citizen owner.
10. Verify persistent complaint and history records.

## 9. Security and Reliability Coverage

Automated scenarios include:

- Invalid and expired JWT rejection.
- Deactivated account restrictions.
- Unauthorized role access.
- Citizen ownership isolation.
- Officer assignment isolation.
- Department restrictions.
- Protected field manipulation.
- Search input handling.
- Geographic validation.
- Pagination validation.
- Transaction rollback and recovery.
- Complaint reference uniqueness sampling.

## 10. Additional Backend Verification

Check database schema consistency:

```bash
python -m alembic check
```

Check installed package compatibility:

```bash
python -m pip check
```

## 11. Pre-Pull-Request Requirements

Before creating or updating a pull request:

- Run the relevant new backend tests.
- Run the complete backend regression suite.
- Run frontend tests.
- Run frontend lint checks.
- Run the frontend production build.
- Resolve test failures.
- Verify dependency consistency.
- Verify database migration consistency.
- Review staged Git changes.
- Confirm sensitive files are not included.

Manual Swagger testing is optional for exploratory testing and project demonstrations.

Passing automated tests does not imply complete code coverage, production readiness or comprehensive security certification.