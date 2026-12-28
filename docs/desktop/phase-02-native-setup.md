# Phase 02 — Native Windows baseline setup (in progress)

## Verified on owner's laptop

Windows PowerShell; Git 2.56.1, Python 3.11.9, Node 26.13.1, pnpm 12.21.0, Rust/Cargo 1.101.0. PostgreSQL 19.0 x64 responds on 127.0.0.1:5432, and the owner verified a successful postgres login and SELECT version(). Docker is not installed and is optional for native development. Upstream uses PostgreSQL 15 and Node 22; compatibility with the owner's versions is not yet established.

## 1. Import the original source

The GitHub connector can write this repository but cannot fetch Git objects from another repository into it: a direct cross-repository branch creation at the pinned commit returned HTTP 422 (object does not exist). Use local Git to fetch the full history, including binary files and licenses. The script preserves the existing main history, accepts only the known README overlap (upstream README wins), verifies the upstream commit is an ancestor, and pushes without force if -Push is supplied.

From the Dental Desk repository:

```powershell
git pull --ff-only origin main
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\desktop\import-upstream.ps1 -Push
git log -3 --oneline
```

The process-scoped execution-policy argument does not change the machine policy. Review the script before running. If Git reports a conflict or push rejection, stop and share the output; never force push. The upstream CI workflows are retained; the normal main push may trigger upstream CI in this private repository, using its Actions quota. No release tags are pushed.

## 2. Create a dedicated synthetic-data database

```powershell
psql -U postgres -h 127.0.0.1 -p 5432
```

At the postgres SQL prompt (one time; if role/database already exists, inspect it and do not drop it):

```sql
CREATE ROLE dental_desk_dev LOGIN;
\password dental_desk_dev
CREATE DATABASE dental_desk_dev OWNER dental_desk_dev;
\q
```

Choose a strong password and keep it private. Do not use the postgres administrator as the application user. Confirm:

```powershell
psql -U dental_desk_dev -h 127.0.0.1 -d dental_desk_dev -c "SELECT current_user, current_database();"
python .\tools\desktop\configure-dev.py
git check-ignore backend/.env
```

The script creates backend/.env once and puts development uploads under LOCALAPPDATA/DentalDesk/development/storage. Never share or commit the .env or patient data. The DB was observed listening on all interfaces earlier; verify listen_addresses and pg_hba.conf and restrict to local access before using sensitive records. Use synthetic demo data only.

## 3. Install PDF native dependencies

WeasyPrint requires Pango on Windows. Install MSYS2 from https://www.msys2.org/ if missing. In its UCRT64 shell run:

```bash
pacman -Syu
pacman -S --needed mingw-w64-ucrt-x86_64-pango
```

If MSYS2 requests a restart, reopen UCRT64 and finish the update first. In PowerShell, set the DLL path (adjust for a non-default install).

```powershell
$env:WEASYPRINT_DLL_DIRECTORIES = 'C:\msys64\ucrt64\bin'
```

Reference: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html

## 4. Start the original FastAPI backend

From the repository root:

```powershell
python -m pip install uv==0.12.9
cd backend
python -m uv sync --frozen --python 3.11
$env:WEASYPRINT_DLL_DIRECTORIES = 'C:\msys64\ucrt64\bin'
$env:FORWARDED_ALLOW_IPS = '127.0.0.1,::1'
.\.venv\Scripts\python.exe -m weasyprint --info
.\.venv\Scripts\python.exe -m app.cli db upgrade
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Each command must succeed before continuing. Use upstream's module-aware migration CLI, not a blanket alembic upgrade. If the locked dependencies do not support Windows, report the actual error; do not discard the lockfile. Keep this terminal running. The uv version matches upstream Dockerfile.

## 5. Prepare and start the original Nuxt frontend with pnpm

In a second PowerShell at the repo root:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health/ready
cd frontend
node scripts/modules-json.mjs ../backend/app/modules
pnpm import
pnpm install --frozen-lockfile --node-linker=hoisted
$env:NUXT_API_PROXY = 'true'
$env:NUXT_API_BASE_URL_SERVER = 'http://127.0.0.1:8000'
$env:NUXT_PUBLIC_API_BASE_URL = 'http://127.0.0.1:3000'
$env:NUXT_DEVTOOLS = 'false'
pnpm run dev --host 127.0.0.1 --port 3000
```

The local generated modules.json contains non-Docker paths; do not commit it. The original npm lockfile remains for upstream Docker/CI. pnpm import creates a candidate pnpm lockfile; do not commit it until resolved dependencies, peer dependencies, build scripts and frontend tests are verified. Review any pnpm build-script prompts individually; do not approve everything indiscriminately. If the local Node 26/pnpm 12 pair fails, use a compatible Node 22 runtime and a compatible pinned pnpm version for the project. Do not delete upstream lockfiles. The hoisted install is a proposed compatibility setting, not yet tested.

## 6. Seed demo data only after backend readiness

In a third PowerShell at repo root:

```powershell
cd backend
$env:PYTHONPATH = (Get-Location).Path
$env:WEASYPRINT_DLL_DIRECTORIES = 'C:\msys64\ucrt64\bin'
.\.venv\Scripts\python.exe scripts/seed_demo.py --lang ta
```

This is for the dedicated disposable development DB only. Never seed a production or existing patient database. Open http://127.0.0.1:3000 and use demo-only admin@demo.clinic / demo1234.

## Phase completion gate

- Pinned upstream commit and license present on origin/main; full Git history retained.
- Backend migrations succeed on the owner's PostgreSQL, /health and /health/ready succeed.
- Frontend pnpm installation and Nuxt startup succeed; login, dashboard, patients and scheduling verified.
- Record versions and actual test results; preserve upstream tests and locks. Run frontend Vitest and backend tests with isolated test databases before claiming compatibility.
- No real patient data; no claims of complete runtime or clinical readiness.

Current status: setup/import helpers committed; upstream import and runtime checks still pending on the owner's laptop. No Tauri implementation in Phase 02 yet.
