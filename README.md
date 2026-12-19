# Internal Equipment Handover & Custody System

Records who has each asset, who handed it over, who received it, when, and in what condition, with an audit log and a custody report.

Live: https://equipment-custody-system.onrender.com/

## What is built
- Assets with a unique code and a QR code image (`/api/assets/{code}/qr.png`)
- Handover records: from, to, condition (new, good, fair, damaged), notes, time
- Custody rules: a handover must come from the current holder (empty means in store); the same person cannot receive twice
- Per-asset history (`/api/assets/{code}`)
- Audit log of every asset creation and handover
- Custody report as CSV
- Asset list, history, QR, writes, audit and report all require the admin token (`X-Admin-Token`, set with `ADMIN_TOKEN`). The public landing page shows no records.
- Small web page for the asset list, handovers and audit log
- The server does not seed records on startup. For local development only, you can run `python seed.py` with a disposable local SQLite database. Do not run it with production settings.

## Run
```
cd backend
pip install -r requirements.txt
ADMIN_TOKEN=choose-one uvicorn app.main:app
```
Or set `CUSTODY_ADMIN_TOKEN` and `CUSTODY_DB_PASSWORD` in your local secret environment before `docker compose up --build`. Use a generated URL-safe database password. Set `DATABASE_URL` for PostgreSQL; without it SQLite is used.

## Stack
Python, FastAPI, SQLAlchemy, PostgreSQL, Docker.
ASP.NET Core, SQL Server, React and Serilog are not part of this version.

Use real custody records only behind a reviewed internal deployment with individual staff sign-in and role checks. This patch still uses a shared admin token. No database migration is included.
