# CivicAI — Complaint Management Architecture

## Overview

Phase 3 introduces municipal grievance registration, tracking, assignment and resolution.

The complaint management module extends the existing authentication, authorization, repository and service architecture implemented during Phase 2.

## Objectives

- Register and track municipal complaints.
- Generate unique public complaint references.
- Assign complaints to municipal departments.
- Allow administrators to assign municipal officers.
- Allow assigned officers to investigate and resolve complaints.
- Maintain complaint status history.
- Enforce role-based and resource-level authorization.
- Support filtering and pagination.

## Complaint Categories

| Category | Department |
|---|---|
| pothole | Road Maintenance |
| garbage | Solid Waste Management |
| streetlight | Electrical |
| water_supply | Water Supply |
| drainage | Drainage |
| sanitation | Health and Sanitation |
| public_property | Public Works |
| other | General Administration |

## Complaint Priorities

- low
- medium
- high
- critical

The default priority is medium.

## Complaint Statuses

- pending
- assigned
- in_progress
- resolved
- closed
- rejected

## Status Transitions

| Current Status | Allowed Next Status |
|---|---|
| pending | assigned, rejected |
| assigned | in_progress, rejected |
| in_progress | resolved, rejected |
| resolved | closed, in_progress |
| closed | None |
| rejected | None |

## Database Models

### Complaint

Stores the complaint reference, citizen, assigned department, assigned officer, title, description, category, priority, status, address, optional geographic coordinates and timestamps.

### ComplaintStatusHistory

Stores complaint status transitions, responsible user, remarks and timestamps.

## Authorization

Citizens can register complaints and access only their own complaints.

Administrators can manage complaints, assign officers and perform authorized status changes.

Officers can access and update complaints assigned to them.

Complaint ownership and officer assignment must be validated before access is granted.

## Transaction Management

Complaint creation, assignment and status updates should persist their corresponding history records within the same database transaction.

Failed operations must roll back without leaving inconsistent complaint records.

## Department Assignment

Initial department assignment uses deterministic category-to-department rules.

Machine learning classification and semantic complaint analysis will be integrated in future phases.

## Testing

Complaint management tests must use isolated temporary databases.

Existing authentication and backend foundation tests must continue passing.

## Development Workflow

Each meaningful feature is developed on a separate Git branch.

Changes are committed after verification and submitted through a GitHub pull request.

The main branch should contain stable and tested functionality.

## Current Status

Architecture and project structure defined.

Database models, services, repositories, APIs, migrations and complaint-specific automated tests are pending implementation.