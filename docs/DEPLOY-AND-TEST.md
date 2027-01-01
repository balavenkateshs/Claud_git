# Deploy and test guide (Windows)

This guide is for a first local test of the app on a Windows PC. Follow the steps in order. Every command is meant to be pasted into **PowerShell**.

## What works today

| Area | Status |
| --- | --- |
| Backend app starts, `/api/health` responds | Works (tested) |
| Database tables (students, courses, enrollments, payments, AD accounts, audit log, roles, permissions, employees) | Works (migrations tested on PostgreSQL 16) |
| Database rules (unique mobile and email, payments cannot be zero, one enrollment per student and course) | Works (tested on PostgreSQL 16) |
| Password hashing and role-based permission logic | Works in code (unit tests only) |
| Docker Compose (PostgreSQL + backend) | Config is valid. **Not yet run end to end.** |
| Login and logout pages or routes | **Not built yet** |
| Public registration form | **Not built yet** |
| Web user interface (React) | **Not built yet** |
| Active Directory CSV generation | **Not built yet** |

So today you can test the backend and the database. You cannot yet log in or register a student through a web page.

## 1. Install the tools

1. **Git**: https://git-scm.com/download/win
2. **Docker Desktop** (recommended): https://www.docker.com/products/docker-desktop/ . Start it once and wait for "Engine running".
3. **Python 3.13** (only needed to run tests without Docker): https://www.python.org/downloads/ . Tick "Add python.exe to PATH" during install.

## 2. Get the code

```powershell
cd $HOME\Documents
git clone https://github.com/balavenkateshs/Claud_git.git
cd Claud_git
git checkout phase-2-auth-rbac
```

`phase-2-auth-rbac` is the newest branch and includes everything listed above.

## 3. Set the database password

```powershell
copy .env.example .env
notepad .env
```

Change `POSTGRES_PASSWORD` to a password of your own, save, and close Notepad. Do not commit `.env` to Git (it is in `.gitignore`).

## 4. Start the app with Docker

```powershell
docker compose up --build
```

The first run downloads images and can take several minutes. When you see `Application startup complete` in the logs, the backend is running. On start, the backend applies the database migrations automatically.

Check the health endpoint in a browser:

    http://localhost:8000/api/health

Expected result:

    {"status":"ok","environment":"development"}

To stop the app, press `Ctrl+C` in the PowerShell window, then run:

```powershell
docker compose down
```

This keeps your data. To delete all data as well, run `docker compose down -v`.

## 5. Run the tests

Tests run without Docker on SQLite, and can also run against the Docker PostgreSQL database.

```powershell
cd backend
py -3.13 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pytest
```

Expected: `16 passed, 3 skipped`. The 3 skipped tests need PostgreSQL.

To run the PostgreSQL tests too, create a test database first, with the password from step 3:

```powershell
cd ..
docker compose exec db psql -U sap -d sap_institute -c "CREATE DATABASE sap_test;"
cd backend
$env:SAP_TEST_DATABASE_URL = "postgresql+psycopg://sap:YOUR-PASSWORD@localhost:5432/sap_test"
pytest
```

Expected: `19 passed`. These tests drop and rebuild their own tables in `sap_test`, so never point `SAP_TEST_DATABASE_URL` at `sap_institute`.

## 6. Apply migrations by hand (optional)

The Docker backend already does this. To run them yourself against the Docker database:

```powershell
cd backend
.venv\Scripts\activate
$env:SAP_DATABASE_URL = "postgresql+psycopg://sap:YOUR-PASSWORD@localhost:5432/sap_institute"
alembic upgrade head
alembic current
```

`alembic current` should print `97631d990582 (head)`.

## 7. Where to look when something fails

- Docker says it can't connect: Docker Desktop is not running. Start it and wait for "Engine running".
- Port 5432 or 8000 is in use: another program is using it. Stop that program, or change the port in `docker-compose.yml`.
- `alembic` cannot connect: check the password in `SAP_DATABASE_URL` matches `.env`.
- Send the output of `docker compose logs backend` when asking for help.

## Reporting results

When you test, please note for each step: the command you ran, and whether the output matched the expected result. Include the last 20 lines of any error.
