# Complaint Management Architecture

## 1. Overview

The CivicAI complaint management module provides a structured
workflow for registering, assigning, investigating, resolving
and tracking municipal grievances.

The module follows a layered modular monolith architecture
using FastAPI, Pydantic, SQLAlchemy and Alembic.

## 2. Architecture Diagram

```mermaid
flowchart TD
    C[Citizen]
    A[Administrator]
    O[Municipal Officer]

    C --> CR[Citizen API Router]
    A --> AR[Administrator API Router]
    O --> OR[Officer API Router]

    CR --> AUTH[Authentication and Role Validation]
    AR --> AUTH
    OR --> AUTH

    AUTH --> CS[Complaint Service]

    CS --> CP[Complaint Permissions]
    CS --> AS[Assignment Service]
    CS --> REP[Repository Interfaces]

    REP --> SQL[SQLAlchemy Repositories]
    SQL --> DB[(Relational Database)]
```

## 3. Architectural Layers

| Layer | Responsibility |
|---|---|
| API | HTTP request and response handling |
| Schema | Input validation and response serialization |
| Service | Business logic and transaction management |
| Permission | Role and resource-level authorization |
| Interface | Repository abstraction |
| Repository | Persistent database operations |
| Model | Database entity definitions |

## 4. Complaint Categories and Department Routing

| Category | Responsible Department |
|---|---|
| pothole | Road Maintenance |
| garbage | Solid Waste Management |
| streetlight | Electrical |
| water_supply | Water Supply |
| drainage | Drainage |
| sanitation | Health and Sanitation |
| public_property | Public Works |
| other | General Administration |

Department routing is currently implemented using
deterministic business rules.

This is not yet an ML-based complaint classification system.

## 5. Complaint Priorities

The supported priorities are:

- low
- medium
- high
- critical

New complaints receive medium priority by default.
Administrators can modify priority for non-terminal complaints.

Automatic severity prediction and SLA enforcement are
planned future features.

## 6. Complaint Lifecycle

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

The state diagram represents allowed lifecycle transitions.
Individual transitions are additionally restricted by role.

## 7. Role Permissions

| Operation | Citizen | Admin | Officer |
|---|---|---|---|
| Register complaint | Yes | No | No |
| View own complaint | Yes | Yes | Assigned only |
| View all complaints | No | Yes | No |
| Assign officer | No | Yes | No |
| Update priority | No | Yes | No |
| Start investigation | No | Yes | Assigned only |
| Resolve complaint | No | Yes | Assigned only |
| Reject complaint | No | Yes | No |
| Reopen resolved complaint | Owner only | Yes | No |
| Close resolved complaint | Owner only | No | No |
| View complaint history | Owner only | Yes | Assigned only |

All operations are subject to valid lifecycle transitions.

Officers must belong to the complaint's responsible
department and be assigned to that complaint.

## 8. Officer Assignment

An administrator assigns a pending complaint to an officer.

The service validates:

1. The complaint exists.
2. The complaint is pending.
3. The selected user is a municipal officer.
4. The officer account is active.
5. The officer belongs to the responsible department.
6. The complaint department is active.

Successful assignment updates the complaint and creates
a corresponding lifecycle history event.

## 9. Transaction Management

Complaint registration, assignment and lifecycle updates
use transaction boundaries.

If an operation fails before commit, the transaction
is rolled back.

This prevents partially persisted complaint and status
history changes.

## 10. Security

The module implements:

- JWT authentication.
- Role-based access control.
- Citizen complaint ownership restrictions.
- Officer assignment and department restrictions.
- Active account validation.
- Protected request field validation.
- Parameterized database queries.
- Pagination and coordinate validation.

Unauthorized access to an individual complaint may return
404 to avoid exposing the existence of another user's data.

## 11. Current Limitations

- Department routing is rule-based rather than ML-based.
- Officer reassignment is not implemented.
- Concurrent complaint update protection requires further work.
- Status history is not a comprehensive field-level audit log.
- In-app notifications, complaint attachment uploads and map-oriented location interfaces are implemented; SLA tracking is not.
- Production security auditing remains pending.
