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
- Writes, the audit log and the report need the admin token (`X-Admin-Token`, set with `ADMIN_TOKEN`)
- Small web page for the asset list, handovers and audit log
- Sample assets load on first start

## Run
```
cd backend
pip install -r requirements.txt
ADMIN_TOKEN=choose-one uvicorn app.main:app
```
Or `docker compose up --build`. Set `DATABASE_URL` for PostgreSQL; without it SQLite is used.

## Stack
Python, FastAPI, SQLAlchemy, PostgreSQL, Docker.
ASP.NET Core, SQL Server, React and Serilog are not part of this version.
