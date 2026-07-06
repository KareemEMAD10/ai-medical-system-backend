# Backend Architecture — EHR Backend System

## Project Overview

This backend provides an API-driven Electronic Health Record system that manages users (patients, doctors, pharmacists, lab/radiology techs), appointments, medical records, prescriptions, financial flows, and notifications. It also includes AI capabilities for (1) explaining medical records and (2) analyzing medical images and complaints.

Purpose: centralize clinical, administrative, and AI-assisted features required by an outpatient health platform.

Main responsibilities:
- Authentication and authorization using JWT
- CRUD for users, patients, records, appointments, medications, and financial entities
- AI-powered review requests and medical image analysis
- Notifications and audit trails
- File storage for uploads (radiology, lab results, attachments)

## Tech Stack

- Backend framework: FastAPI (Python)
- ORM: SQLAlchemy + SQLAlchemy ORM
- Database: default SQLite (configurable via `DATABASE_URL`) — supports Postgres/MySQL when configured
- Authentication: OAuth2 password flow + JWT (python-jose) and password hashing (passlib / bcrypt)
- API architecture: RESTful endpoints grouped by APIRouter (`/api/v1/*`)
- AI/ML integrations: Google GenAI (`genai`) via `GeminiClient`, Groq fallback, and local sklearn model (`ml_predictor`) for demo predictions
- Background/Storage: local filesystem for `uploads/` and `static/` directories; ML models stored in `models/` or configured path
- Third-party services: Google GenAI, Groq, potentially external payment/gateway integrations (not in repo)

## Folder Structure Explanation

- `app/main.py`: FastAPI application entrypoint; registers routers and mounts static/upload directories.
- `app/core/config.py`: Central settings and environment variable defaults (DB URL, secrets, directories, API keys).
- `app/core/security.py`: Password hashing, JWT creation/decoding, dependency helpers for role checks.
- `app/api/v1/endpoints/`: REST route handlers. Each file defines an `APIRouter` with a `prefix` and multiple HTTP handlers.
- `app/api/v1/schemas/`: Pydantic request/response models used by endpoints.
- `app/application/services/`: Business logic layer; wraps DB operations and cross-cutting logic (AI review service, notification service).
- `app/domain/`: Domain entities and enums (lightweight domain modelling).
- `app/infrastructure/database/`: SQLAlchemy `Base`, engine and `get_db` generator (DB sessions).
- `app/infrastructure/models/`: SQLAlchemy table models mapping to database tables (users, records, notifications, AI models).
- `app/infrastructure/ai/`: AI integration clients and local model predictors (`gemini_client.py`, `ml_predictor.py`).
- `app/infrastructure/repositories/`: Data access repositories (thin wrappers around DB queries).
- `uploads/`, `static/`: Runtime file storage for uploaded content and static assets.

## System Architecture

High level request lifecycle:
1. Client sends HTTP request to `uvicorn`/FastAPI server.
2. FastAPI matches the path to an `APIRouter` and executes dependency resolution (e.g., `get_db`, `get_current_user`).
3. Business logic in endpoint calls services/repositories which interact with SQLAlchemy sessions.
4. For AI tasks, service calls `GeminiClient` or local `ml_predictor`; responses are persisted in AI tables (e.g., `ai_explanations`, `ai_review_requests`).
5. Response serialized by Pydantic and returned to client.

**Mermaid: High-level architecture**

```mermaid
graph LR
  Client -->|HTTP| FastAPI[FastAPI App]
  FastAPI --> Routers[APIRouters (/api/v1/*)]
  Routers --> Services[Application Services]
  Services --> Repos[Repositories]
  Repos --> DB[(Database)]
  Services --> AI[Gemini / Groq / Local ML]
  FastAPI --> Filesystem[uploads/ static/]
  AI -->|LLM calls| ExternalAI[Google GenAI / Groq]
```

### API flow
- `app/main.py` mounts routers with prefix `/api/v1`. Each router groups domain endpoints (auth, patients, doctors, ai, financial, notifications, etc.).
- Authorization enforced via `Depends(get_current_user)` and role-specific dependencies like `check_doctor`.

### Authentication Flow
- `POST /api/v1/auth/login` uses OAuth2 password form (`username`=email) to validate credentials.
- `create_access_token()` generates JWT with `sub` (username) and `role` claims.
- Protected endpoints depend on `oauth2_scheme` and `get_current_user` to decode and validate token.

### Database Interaction
- SQLAlchemy `SessionLocal` created in `app/infrastructure/database/session.py` and provided via `get_db()` dependency.
- Models in `app/infrastructure/models` map to tables; `Base.metadata.create_all(bind=engine)` in `app/main.py` ensures tables exist.

### AI Prediction Flow
- User requests AI review: patient creates `AIReviewRequestModel` (status `pending_doctor`).
- Doctor approves request; service `AIReviewService.approve_review` calls `GeminiClient.get_response(...)` with medical record context.
- AI result saved back to `AIReviewRequestModel.ai_response` and status becomes `completed`.
- `GeminiClient` will call Google GenAI; on failure it falls back to Groq.

## Database Architecture

Key models (non-exhaustive):

- `UserModel` (`users`): id, username, email, hashed_password, role, specialty, facility_name, license_number, is_verified, timestamps.
- `MedicalRecordModel` (`medical_records`): id, patient_id -> `users.id`, doctor_id -> `users.id`, chief_complaint, symptoms (JSON), diagnosis, treatment_plan, is_chronic, timestamps.
- `AIExplanationModel` (`ai_explanations`): id, record_id -> `medical_records.id`, simplified_text, status, timestamps.
- `AIReviewRequestModel` (`ai_review_requests`): id, patient_id, doctor_id, medical_record_id, request_reason, status, ai_response, timestamps.
- `NotificationModel` (`notifications`): id, user_id -> `users.id`, title, message, type, is_read, timestamps.

Relationships:
- `User` 1--* `MedicalRecord` (as patient and as doctor)
- `MedicalRecord` 1--* `AIExplanation`
- `MedicalRecord` 1--* `AIReviewRequest`

```mermaid
erDiagram
    USERS ||--o{ MEDICAL_RECORDS : has
    MEDICAL_RECORDS ||--o{ AI_EXPLANATIONS : generates
    USERS ||--o{ AI_REVIEW_REQUESTS : requests
    MEDICAL_RECORDS ||--o{ AI_REVIEW_REQUESTS : related_to
    USERS ||--o{ NOTIFICATIONS : receives
```

## Security

- Password hashing: `passlib` with bcrypt via `pwd_context` in `core/security.py`.
- Token-based auth: OAuth2 password flow and JWT created with `python-jose` using `SECRET_KEY` and `ALGORITHM` from config.
- Role-based authorization: helper dependencies `check_admin`, `check_doctor`, etc., raise `HTTPException(403)` when unauthorized.
- Input validation: Pydantic models validate request bodies; additional checks performed in endpoints.
- Error handling: endpoints raise `HTTPException` for 4xx/5xx conditions; FastAPI returns JSON errors.

## Improvements (Selected)

- Performance:
  - Move from SQLite to Postgres for concurrency and persistence in production.
  - Add connection pooling and tune SQLAlchemy settings for larger loads.
  - Introduce async DB layer (Databases/SQLModel/async SQLAlchemy) for non-blocking I/O.

- Observability & reliability:
  - Add structured logging (e.g., structlog) and centralized log forwarding.
  - Add metrics (Prometheus) and tracing (OpenTelemetry).
  - Add retry/backoff on external AI calls and circuit-breaker patterns.

- Security & correctness:
  - Rotate `SECRET_KEY` and store secrets in environment or secret manager.
  - Enforce stricter CORS origins in production.
  - Add rate limiting on sensitive endpoints.

- Scalability:
  - Containerize the app (Docker) and orchestrate with Kubernetes.
  - Use object storage (S3) for uploads and CDN for static assets.
  - Move long-running AI tasks to background workers (Celery/RQ) and persist job state.


