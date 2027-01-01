# Run and test the app on Windows (native, no Docker)

This guide runs the app directly on your Windows PC with Python. Paste each command into **PowerShell**, in order.

**Status of this guide:** the same commands were run on a Linux machine, where the backend starts, the health check answers, migrations run on PostgreSQL 16 and on SQLite, and all tests pass. It has **not yet been run on Windows**. If a step fails, send us the full error text.

## What works today

| Area | Status |
| --- | --- |
| Backend starts, `/api/health` responds | Works |
| Database tables and migrations (PostgreSQL 16 and SQLite) | Works |
| Database rules: unique mobile and email, no zero payments, one enrollment per student and course | Works (tested on PostgreSQL) |
| Password hashing and permission logic | Works (unit tests) |
| Login pages or routes | **Not built yet** |
| Public registration form | **Not built yet** |
| Web user interface | **Not built yet** |
| Active Directory CSV generation | **Not built yet** |

So today you can run and test the backend and the database. You cannot yet log in or register a student through a web page.

## 1. Install Python

Download Python 3.13 from https://www.python.org/downloads/windows/ . During install, tick **"Add python.exe to PATH"**.

Check it in PowerShell:

```powershell
py -3.13 --version
```

Expected: `Python 3.13.x`.

## 2. Choose a database

You have two options.

- **SQLite (quick start, no install).** Good for a first run. Skip to step 3 and use the SQLite line in step 4.
- **PostgreSQL 16 (recommended).** Download from https://www.postgresql.org/download/windows/ . Keep the default port 5432, and remember the `postgres` password you set. Then create the app database and user. In PowerShell:

```powershell
& "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -c "CREATE ROLE sap LOGIN PASSWORD 'choose-a-password' CREATEDB;"
& "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -c "CREATE DATABASE sap_institute OWNER sap;"
& "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -c "CREATE DATABASE sap_test OWNER sap;"
```

Replace `choose-a-password` with your own password. Use the same password in step 4.

## 3. Get the code and install the packages

```powershell
cd $HOME\Documents
git clone https://github.com/balavenkateshs/Claud_git.git
cd Claud_git
git checkout phase-2-auth-rbac
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The last command takes a minute or two. It does not need you to activate the environment, so PowerShell's script policy does not block it.

## 4. Create the settings file

```powershell
copy .env.example .env
notepad .env
```

In Notepad, keep **one** `SAP_DATABASE_URL` line active:

- PostgreSQL: `SAP_DATABASE_URL=postgresql+psycopg://sap:choose-a-password@localhost:5432/sap_institute`
- SQLite: `SAP_DATABASE_URL=sqlite:///./data/sap_quickstart.db`

Save and close Notepad. The file `backend\.env` holds your password, so do not share it or commit it to Git. It is already in `.gitignore`.

## 5. Create the tables

Run this from the `backend` folder:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
```

Expected: a line ending in `Running upgrade  -> 97631d990582, initial core schema`. Check the result:

```powershell
.\.venv\Scripts\alembic.exe current
```

Expected: `97631d990582 (head)`.

## 6. Start the app

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

Leave this window open. The app is running when you see `Application startup complete`.

Open a second PowerShell window and check the health endpoint:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
```

Expected output: `status` is `ok` and `environment` is `development`. You can also open http://127.0.0.1:8000/api/health in a browser, and http://127.0.0.1:8000/docs to see the API list.

To stop the app, go back to its window and press `Ctrl+C`.

## 7. Run the tests

From the `backend` folder:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Expected: `16 passed, 3 skipped`. The 3 skipped tests need PostgreSQL.

To run the PostgreSQL tests as well (PostgreSQL only, using the `sap_test` database from step 2):

```powershell
$env:SAP_TEST_DATABASE_URL = "postgresql+psycopg://sap:choose-a-password@localhost:5432/sap_test"
.\.venv\Scripts\python.exe -m pytest -q
Remove-Item Env:SAP_TEST_DATABASE_URL
```

Expected: `19 passed`. These tests drop and rebuild their own tables in `sap_test`. Never point `SAP_TEST_DATABASE_URL` at `sap_institute`.

## 8. Troubleshooting

- `py` is not recognised: reinstall Python and tick "Add python.exe to PATH", then open a new PowerShell window.
- `password authentication failed`: the password in `backend\.env` does not match step 2.
- `could not connect to server`: PostgreSQL is not running. Open the Windows Services app and start "postgresql-x64-16".
- Port 8000 in use: change `--port 8000` in step 6 to another number, such as 8080.
- Send us the full error text and the output of the command you ran.

## Optional: Docker

The repository also contains `docker-compose.yml`. It is not the recommended path, and it has **not been run end to end yet**. Only use it if you already use Docker Desktop. Run it from the repository root with `docker compose up --build`.
