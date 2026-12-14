# CivicAI Automated Testing Guide

## 1. Testing Strategy

CivicAI uses automated testing to verify application
behavior, business logic, security restrictions and
database integrity.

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

- Pytest
- FastAPI TestClient
- SQLAlchemy
- Temporary SQLite databases
- Pytest fixtures
- Parameterized tests
- Monkeypatch-based fault injection

## 3. Running All Tests

From the project root, with the virtual environment active:

```bash
python -m pytest
```

No running Uvicorn server is required for the
in-process API integration tests.

## 4. Running Individual Test Suites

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

## 5. Debugging Test Failures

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

## 6. Test Isolation

Complaint integration tests use temporary databases
provided by shared pytest fixtures.

Tests create fictional accounts and complaint records.

The development database is not intended to be modified
by these automated integration tests.

## 7. End-to-End Complaint Workflow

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

## 8. Security and Reliability Coverage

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

## 9. Phase 3 Regression Target

The planned cumulative regression suite contains 315 tests
after Phase 3, Step 15.

Actual test results must be confirmed by running Pytest.

Passing these tests does not imply complete code coverage
or comprehensive production security certification.

## 10. Additional Verification

Check database schema consistency:

```bash
python -m alembic check
```

Check installed package compatibility:

```bash
python -m pip check
```

## 11. Pre-Pull-Request Requirements

Before creating a pull request:

- Run the relevant new tests.
- Run the complete regression suite.
- Resolve test failures.
- Verify dependency consistency.
- Verify database migration consistency.
- Review staged Git changes.
- Confirm sensitive files are not included.

Manual Swagger testing is optional for exploratory
testing and project demonstrations.
