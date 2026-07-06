# EHR Backend System

This repository contains the backend for an Electronic Health Record (EHR) system with integrated AI services for clinical explanations and image analysis.

See `architecture.md` for a full architecture overview and `api-documentation.md` for an endpoint reference.

Quick start

1. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

2. Configure environment variables (optional). See `app/core/config.py` for defaults.

3. Run the application:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Notes

- Default database is SQLite (`ehr.db`) but `DATABASE_URL` environment variable can point to Postgres/MySQL.
- AI integrations require `GOOGLE_API_KEY` and/or `GROQ_API_KEY` for production-grade LLM calls.
