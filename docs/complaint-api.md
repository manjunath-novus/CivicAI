# Complaint REST API Reference

## 1. Base URL

Local development:

http://127.0.0.1:8000/api/v1

Interactive OpenAPI documentation:

http://127.0.0.1:8000/docs

## 2. Authentication

Protected endpoints require a valid JWT access token.

Authorization header:

```http
Authorization: Bearer ACCESS_TOKEN
```

Access tokens are obtained from:

```http
POST /api/v1/auth/login
```

The login endpoint accepts OAuth2 form data, with the
registered email supplied as the username.

## 3. Citizen Complaint APIs

All endpoints require the citizen role.

| Method | Endpoint | Description |
|---|---|---|
| POST | /complaints | Register complaint |
| GET | /complaints | List own complaints |
| GET | /complaints/reference/{reference_id} | Track own complaint by reference |
| GET | /complaints/{complaint_id} | Retrieve own complaint |
| GET | /complaints/{complaint_id}/history | Retrieve status history |
| PATCH | /complaints/{complaint_id}/status | Close or reopen resolved complaint |

### Register Complaint

```http
POST /api/v1/complaints
```

Example request:

```json
{
    "title": "Large pothole on main road",
    "description": "A large pothole is causing inconvenience to vehicles and pedestrians.",
    "category": "pothole",
    "address": "Fictional Main Road, Bengaluru",
    "latitude": 12.9716,
    "longitude": 77.5946
}
```

Success status: 201 Created.

The server automatically determines the responsible
department, initial priority, citizen identity, complaint
reference and initial pending status.

### Citizen Status Update

```http
PATCH /api/v1/complaints/{complaint_id}/status
```

Example request:

```json
{
    "status": "closed",
    "remarks": "Resolution confirmed by citizen."
}
```

Citizens can close or reopen their resolved complaints.

## 4. Administrator Complaint APIs

All endpoints require the administrator role.

| Method | Endpoint | Description |
|---|---|---|
| GET | /admin/complaints | List all complaints |
| GET | /admin/complaints/{complaint_id} | Retrieve complaint |
| GET | /admin/complaints/{complaint_id}/history | Retrieve history |
| PATCH | /admin/complaints/{complaint_id}/assign | Assign officer |
| PATCH | /admin/complaints/{complaint_id}/priority | Update priority |
| PATCH | /admin/complaints/{complaint_id}/status | Update status |

### Assign Officer

```http
PATCH /api/v1/admin/complaints/{complaint_id}/assign
```

Example request:

```json
{
    "officer_id": 2,
    "remarks": "Assigned for investigation."
}
```

The officer ID must identify an existing eligible officer.
The value above is illustrative.

### Update Priority

```http
PATCH /api/v1/admin/complaints/{complaint_id}/priority
```

Example request:

```json
{
    "priority": "high"
}
```

### Administrative Status Update

```json
{
    "status": "rejected",
    "remarks": "Duplicate demonstration complaint."
}
```

All administrative lifecycle changes must comply
with the permitted state transitions.

## 5. Municipal Officer Complaint APIs

All endpoints require the officer role.

| Method | Endpoint | Description |
|---|---|---|
| GET | /officers/complaints | List assigned complaints |
| GET | /officers/complaints/{complaint_id} | Retrieve assigned complaint |
| GET | /officers/complaints/{complaint_id}/history | Retrieve history |
| PATCH | /officers/complaints/{complaint_id}/status | Update status |

### Start Investigation

```json
{
    "status": "in_progress",
    "remarks": "Site inspection initiated."
}
```

### Resolve Complaint

```json
{
    "status": "resolved",
    "remarks": "Repair completed in the demonstration scenario."
}
```

Officers cannot assign, reject, close or reopen complaints.

## 6. Complaint List Filters

The complaint list endpoints support:

| Parameter | Description |
|---|---|
| category | Complaint category |
| priority | Complaint priority |
| status | Current lifecycle status |
| department_id | Responsible department |
| officer_id | Assigned officer |
| search | Search complaint text and reference |
| skip | Pagination offset |
| limit | Maximum returned records |

Default skip: 0.

Default limit: 20.

Maximum limit: 100.

Filters do not override authenticated user ownership
or department restrictions.

## 7. Supported Status Values

- pending
- assigned
- in_progress
- resolved
- closed
- rejected

## 8. Supported Priority Values

- low
- medium
- high
- critical

## 9. HTTP Response Codes

| Status Code | Meaning |
|---|---|
| 200 | Successful operation |
| 201 | Complaint created |
| 401 | Missing, expired or invalid authentication |
| 403 | Unauthorized role or operation |
| 404 | Missing or inaccessible resource |
| 409 | Business rule or lifecycle conflict |
| 422 | Request validation failure |
| 500 | Unexpected server error |
| 503 | Department routing or availability failure |

## 10. Error Response

CivicAI uses structured application error responses.

Illustrative example:

```json
{
    "success": false,
    "error": {
        "code": "APPLICATION_ERROR",
        "message": "Description of the error."
    }
}
```

The specific error code and message depend on the operation.

## 11. API Documentation Notes

The endpoint examples use fictional complaint data.

Actual database identifiers and complaint references
are generated by the application.

The generated OpenAPI specification is the authoritative
reference for request and response schema details.
