# API Documentation — EHR Backend System

Base URL: `/api/v1`

Notes:
- All protected endpoints require `Authorization: Bearer <token>` header obtained from `POST /auth/login`.
- JSON examples use simplified shapes; refer to Pydantic schemas in `app/api/v1/schemas` for exact types.

## Authentication

### Register
- Method: POST
- URL: `/api/v1/auth/register`
- Request body (JSON):
```json
{
  "username": "alice",
  "email": "alice@example.com",
  "password": "secret",
  "role": "patient"
}
```
- Response: `UserResponse` (id, username, email, role, ...)
- Purpose: Create a new user (patient/doctor/pharmacist/etc.)

### Login
- Method: POST
- URL: `/api/v1/auth/login`
- Form: `application/x-www-form-urlencoded` with fields `username` (email) and `password`.
- Response: `Token` {access_token, token_type, role, user_id}
- Purpose: Authenticate and obtain JWT.

### Get current user
- Method: GET
- URL: `/api/v1/auth/me`
- Headers: `Authorization: Bearer <token>`
- Response: `UserResponse`
- Purpose: Retrieve authenticated user profile.

## AI Endpoints (`/api/v1/ai`)

### Analyze complaint
- Method: POST
- URL: `/api/v1/ai/analyze-complaint`
- Request (JSON): `{ "complaint": "...", "complaint_title": "...", "patient_info": {...} }`
- Response: `{ "analysis": "<LLM output>", "status": "success" }`
- Purpose: Ask LLM to analyze a free-text complaint and return a human-friendly analysis.

### Request AI Review
- Method: POST
- URL: `/api/v1/ai/reviews/request`
- Request (JSON): `AIReviewRequestCreate` { "medical_record_id": int, "request_reason": str }
- Response: `AIReviewRequestResponse` (created object)
- Purpose: Patient requests an AI-assisted review of a medical record (doctor approval required).

### Get pending reviews (doctor)
- Method: GET
- URL: `/api/v1/ai/reviews/pending`
- Response: List of `AIReviewRequestResponse`
- Purpose: Doctor retrieves pending AI review requests to approve/reject.

### Approve review (doctor)
- Method: POST
- URL: `/api/v1/ai/reviews/{review_id}/approve`
- Request body: `{ "approve": true }
- Response: `{ "status": "completed", "ai_response": "..." }`
- Purpose: Doctor approves and triggers LLM analysis; AI response persisted.

### List my requests (patient)
- Method: GET
- URL: `/api/v1/ai/reviews/my-requests`
- Response: List of `AIReviewRequestResponse`
- Purpose: Patient lists their AI review requests and results.

### Get review details
- Method: GET
- URL: `/api/v1/ai/reviews/{review_id}`
- Response: `AIReviewRequestResponse`-like object
- Purpose: Fetch a single AI review request details.

## Appointments (summary)

- `POST /api/v1/appointments/book` — Book appointment (patient); body includes doctor_id, datetime, reason.
- `GET /api/v1/appointments/my` — List my appointments (patient/doctor depending on role).
- `GET /api/v1/appointments/all` — Admin/doctor: list all appointments.
- `PUT /api/v1/appointments/{appointment_id}/approve` — Approve appointment.
- `PUT /api/v1/appointments/{appointment_id}/reschedule` — Reschedule appointment.

(See file `app/api/v1/endpoints/appointments.py` for fields and responses.)

## Admin endpoints (summary)

- `GET /api/v1/admin/pending-verifications` — List unverified professionals.
- `POST /api/v1/admin/verify-user/{user_id}` — Verify a professional account.
- `GET /api/v1/admin/dashboard-stats` — Dashboard metrics.
- `GET /api/v1/admin/users` — List system users.
- `POST /api/v1/admin/predict-chronic-risk` — Admin triggers local ML predictor (see `ml_predictor.py`).

## Patients, Records, Notifications, Financial, Prices, Medications, Pharmacy, Labs, Radiology

Each of these domains exposes RESTful endpoints under `app/api/v1/endpoints/*`. Representative routes include:

- Patients: `POST /patients` (create), `GET /patients/{id}` (retrieve), `PUT /patients/{id}` (update), `GET /patients/{id}/medical-records`.
- Medical records: `POST /patients/records` (create record using `MedicalRecordCreate`), `GET /patients/{id}/records`.
- Notifications: `GET /notifications/my`, `POST /notifications/send` (admin/service), `PUT /notifications/{id}/read`.
- Financial: endpoints for payments, balances, and earnings.

Refer to the source files in `app/api/v1/endpoints/` for full request/response details.

## File & Static Routes

- `/files/radiology/{scan_id}/{filename}` — Serves radiology files stored under `uploads/radiology/{scan_id}/`.
- `/static/*` and `/uploads/*` are mounted by FastAPI to serve assets and uploaded files.

## Error Handling

- 4xx errors are raised with `HTTPException` and a JSON `detail`.
- Authentication/authorization failures return 401/403 status codes respectively.


## Where to find precise schemas

- Pydantic schemas live in `app/api/v1/schemas/` — consult these files for exact request and response types.



