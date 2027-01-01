# SAP Training Institute Management System

Student registration, approvals, fees and payments, Active Directory CSV
integration, expiry tracking and reporting for an SAP training institute.

Design reference: Phase 1 Design Pack (SRS, field definitions, workflow,
AD CSV design, role matrix, database, screens, reports, roadmap).
https://claude.ai/artifact/2HAKem1PSyqoLrvQ1Eb3nM

## Status

- Phase 2 (foundation), first slice: backend skeleton, settings, health endpoint, tests.
- Not yet built: login routes, route-level permission checks, public registration form, React frontend, AD CSV generation.

## Layout

- `backend/` FastAPI application (`app/`), tests (`tests/`)
- `docker-compose.yml` PostgreSQL and backend
- Targets: web app in any modern browser, and Windows. Linux deployment is out of scope for now.

## Deploy and test on Windows

See [docs/DEPLOY-AND-TEST.md](docs/DEPLOY-AND-TEST.md) for step-by-step native Windows instructions (no Docker), and for what works today.

## Run tests

    cd backend
    python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    pytest

## Run with Docker

    docker compose up --build
    curl http://localhost:8000/api/health
