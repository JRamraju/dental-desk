# Dental Desk — Phase 01: DentalPin repository analysis

Date: 2026-12-28. Status: static architecture and module inventory complete; runtime validation pending Phase 02. This is not a line-by-line security audit or a desktop build.

## Scope and baseline

- Source: https://github.com/dentalpin/dentalpin
- Destination: https://github.com/JRamraju/dental-desk (private, main branch, existing README only before this commit).
- Pinned upstream commit: [97d8abcfde6d938de85bc1be9c21997c692ea03b](https://github.com/dentalpin/dentalpin/commit/97d8abcfde6d938de85bc1be9c21997c692ea03b), 2026-12-27 UTC.
- Package manifests declare 2.0.0 (not necessarily a release tag).
- Preserve original UI, frameworks, modules, data model, authorization, locale support, clinical logic and web deployment. Add Tauri 2 and a local runtime profile. Windows x64 is the proposed initial target, not yet confirmed.
- Local frontend package manager: **pnpm**, as requested by the owner. Keep the upstream npm lockfile and existing Docker/CI behavior at baseline; evaluate a reproducible pnpm lockfile and any CI or packaging changes in Phase 02. Do not change dependency versions merely to change package managers.
- No application source files are imported or changed in Phase 01.

## Verified architecture

| Layer | Upstream facts | Desktop decision |
|---|---|---|
| Frontend | Vue, Nuxt ^4.4.2, Nuxt UI ^4.5.1, Tailwind ^4.2.1, TypeScript ^5.9.3, i18n | Retain original SSR/Nitro and module layers |
| Node | engines ^20.19.0 or >=22.12.0; production image uses Node 22 | Recommend Node 22 >=22.12 for local dev; pin distributable runtime |
| Backend | Python >=3.11, FastAPI, Uvicorn, SQLAlchemy async, asyncpg, Pydantic | Package existing backend, templates, CLI and entry-point metadata |
| Database | PostgreSQL 15, Alembic, module-specific migration branches | Private local cluster; retain PostgreSQL and migration CLI |
| Authentication | JWT access/refresh HttpOnly cookies, CSRF double-submit, RBAC, MFA | Preserve controls and same-origin SSR; verify WebView behavior |
| Jobs | APScheduler in FastAPI lifespan | One supervised backend instance |
| Storage | Local filesystem default; optional S3 | Per-user app-data directories |
| Proxy | Caddy production gateway; opt-in Nitro /api/v1 proxy | Local same-origin gateway or equivalent; verify SSE and every route |
| Testing | pytest, Vitest, Playwright; CI lint, typecheck, docs, manifest/catalog checks | Preserve tests; add desktop regression coverage |
| Desktop | No Tauri integration identified in inspected root inventory | Add Tauri 2/Rust, minimal native capabilities |

## Source map

- backend/app/main.py, config.py, database.py: ASGI, settings and async sessions.
- backend/app/core/: authentication, scheduling and shared infrastructure.
- backend/app/modules/ and backend/pyproject.toml: module packages and registered entry points.
- backend/alembic/, backend/app/cli/, backend/docker-entrypoint.sh: database lifecycle. The entrypoint uses `python -m app.cli db upgrade`, not an indiscriminate Alembic upgrade of every module.
- backend/templates/, backend/scripts/, backend/tests/, backend/uv.lock: templates, seeds, tests and locked dependencies.
- frontend/app/, frontend/server/: Vue/Nuxt application and server middleware/routes.
- frontend/modules.json and frontend/scripts/modules-json.mjs: layer and route manifest. The checked-in snapshot lists Docker paths and 56 layers; the generator scans all available layers.
- frontend/package.json, package-lock.json, Dockerfile.prod: dependency manifest and Nitro build. Production launches `node .output/server/index.mjs`; build uses 7168 MB Node heap.
- docker-compose.yml, docker-compose.prod.yml, Caddyfile, .env.example, .env.prod.example: original development and production topology.
- docs/technical/, scripts/, .github/workflows/: documentation, demo/reset/E2E utilities and CI.

## Module inventory

63 backend entry points, 56 frontend layers in the checked-in manifest. These counts do not mean every module is active by default or has its own screen. The groups below are for regression planning, not upstream dependency order.

| Group | Module IDs | Count |
|---|---|---:|
| Patient and clinical | patients, patients_clinical, patient_intake, patient_timeline, patient_relationships, patient_segments, clinical_notes, odontogram, periodontogram, orthodontics, treatment_plan, medical_reference, medication_catalog, prescriptions, media, imaging_viewer, imaging_ai, documents | 18 |
| Scheduling and engagement | agenda, schedules, online_booking, recalls, recall_reminders, notifications, leads, contacts | 8 |
| Finance and reporting | catalog, budget, billing, payments, expenses, reports, accounting_export, india_gst, treasury, payment_gateways, razorpay, verifactu, nav_online, sdi_it, sistema_ts | 15 |
| Inventory and laboratory | inventory, treatment_consumables, lab_orders, suppliers, supplier_items, purchase_orders, inventory_reorder, supplier_ratings | 8 |
| Staff and governance | staff_tasks, staff_attendance, payroll, activity_journal, gdpr | 5 |
| Integrations and automation | integrations, migration_import, copilot, whatsapp_kapso, whatsapp_manual, whatsapp_webhook, whatsapp_evolution, telephony, sms_gateway | 9 |

Preserve all modules, manifests, permissions, migration histories, locales (including Tamil and English), India GST support, and default module activation behavior. Verify actual activation in Phase 02 and each workflow in Phase 07.

## Proposed local topology

Tauri WebView -> validated loopback origin -> Nuxt Nitro + same-origin API gateway -> FastAPI -> PostgreSQL 15 and local files.

Do not convert to static SPA by default: SSR session refresh, host-only cookies, CSRF, Nitro middleware, public booking and server API proxy already use server features. Evaluate Nitro's existing proxy first; use local Caddy or equivalent only if needed. Gateway implementation remains a prototype decision. Bind services to loopback, disallow untrusted privileged IPC, open external links outside the privileged window and use narrowly scoped native permissions.

Startup order: single-instance lock, resolve app-data directories and secrets, start PostgreSQL and wait for readiness, run module-aware migrations, start FastAPI and verify /health/ready, start Nitro and verify origin, open window. Gracefully stop only owned processes, in reverse order. Handle conflicts, crashes, migration failures and data preservation on upgrade/uninstall.

## Risks and acceptance gates

| Risk | Required work |
|---|---|
| Linux/Docker paths and module discovery | Regenerate cross-platform layer paths; package module entry points, catalogs, templates, migrations and assets |
| pnpm | Import the existing npm lock, check peer/dependency differences and build-script policies, test module layers; pin pnpm version and commit lock only after validation |
| PDF | Package Windows-compatible WeasyPrint native dependencies (Pango and fonts); test multilingual PDFs including Tamil |
| Imaging and cryptography | Validate Windows wheels, DICOM codecs, optional models and native libraries |
| Auth/security | Test refresh, SSR, CSRF, RBAC, MFA, trusted proxy, secure local origin; no broad CSP/CORS or production security bypass |
| PostgreSQL | Private cluster credentials, authenticated local access, migration CLI, backup before upgrades |
| Data protection | Generate independent secrets, restrict filesystem access, prevent PHI in logs; backup/restore DB, files and necessary secrets |
| Offline | Local clinical/financial functions are targets. Cloud AI, messaging, remote booking, external payment and tax services may require internet and configuration |
| License | BSL 1.1 permits copying/modification/redistribution and production use under its commercial dental-management SaaS restriction; conversion to Apache 2.0 four years after publication of the licensed version. Retain notices; review trademark and dependency/runtime redistribution permissions. No compliance certification. |
| Installer | Verify WebView2, signatures, clean installs, upgrades, rollback and uninstall without silent patient data deletion |

## Phase 01 pull and review

```bash
git clone https://github.com/JRamraju/dental-desk.git
cd dental-desk
git pull --ff-only origin main
cat docs/desktop/phase-01-repository-analysis.md
```

Already cloned? Run only pull and cat from the repo root. There is no application run command in Phase 01, since this commit contains analysis only.

## Phase 02 preview: original baseline and pnpm

For independent baseline testing, use a separate checkout so the destination repo is not overwritten. Run in Git Bash on Windows with Docker Desktop and Git installed:

```bash
git clone https://github.com/dentalpin/dentalpin.git dentalpin-baseline
cd dentalpin-baseline
git checkout --detach 97d8abcfde6d938de85bc1be9c21997c692ea03b
cp .env.example .env
```

Edit .env before startup: set POSTGRES_PASSWORD and unique SECRET_KEY (at least 32 chars), disable real email and external providers; do not commit secrets. Restrict published Docker ports to loopback on a local test machine. Use synthetic data only. The upstream Compose development setup retains its original npm tooling internally.

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl -f http://localhost:8000/health
curl -f http://localhost:8000/health/ready
./scripts/seed-demo.sh --lang ta
```

Open http://localhost:3000. Demo-only login: admin@demo.clinic / demo1234. Do not seed a real clinic DB. For host frontend testing with pnpm, from the baseline repo after setup:

```bash
node --version
pnpm --version
cd frontend
node scripts/modules-json.mjs ../backend/app/modules
pnpm import
pnpm install --frozen-lockfile
pnpm run dev --host 127.0.0.1 --port 3001
```

The generated manifest is environment-specific; do not commit it with local paths. The pnpm commands are a proposed compatibility check, not executed. pnpm version, dependency resolution, required dependency build scripts and module resolution need validation. If using port 3001, set the backend allowed origins and same-origin proxy settings appropriately (NUXT_API_PROXY=true, NUXT_API_BASE_URL_SERVER=http://127.0.0.1:8000 and NUXT_PUBLIC_API_BASE_URL=http://127.0.0.1:3001); verify auth and SSR. Prefer the original Docker baseline first. Run frontend tests with `pnpm exec vitest run`, typecheck with `pnpm run typecheck`, and backend tests with `docker compose exec backend python -m pytest -v`. Stop using `docker compose down` without -v to retain data.

## Development gates

1. Static repository analysis and commit this report.
2. Import pinned upstream source preserving history, license and existing report; run original app and validate pnpm.
3. Integrate Tauri shell.
4. Package/supervise local backend.
5. Integrate local PostgreSQL and migrations.
6. Frontend/desktop compatibility, routing, auth, module layers and UI parity.
7. Regression tests for all modules, using test credentials for external integrations.
8. Local data security, backup/restore and offline behavior.
9. Windows installer and lifecycle.
10. End-to-end testing and release.

Use additive commits, never force-push or overwrite unrelated work. Record the phase commit, pull and run commands, test outcomes and blockers at each handoff.

## Evidence and limitations

Pinned source: https://github.com/dentalpin/dentalpin/tree/97d8abcfde6d938de85bc1be9c21997c692ea03b

Reviewed README.md, LICENSE, backend/pyproject.toml, backend/Dockerfile, backend/docker-entrypoint.sh, backend/app/main.py, backend/app/config.py, backend/app/database.py, backend/app/core/auth/cookies.py, frontend/package.json, frontend/nuxt.config.ts, frontend/modules.json, frontend/scripts/modules-json.mjs, frontend/Dockerfile.prod, frontend/server/routes/api/v1/[...path].ts, docker-compose.yml, docker-compose.prod.yml, Caddyfile, .env.example, scripts/seed-demo.sh and directory inventories. Some large files were sampled. No application, tests, pnpm install or installer were executed during this phase. No clinical readiness claim.
