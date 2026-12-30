# Phase 04 — Managed local FastAPI lifecycle (Windows development)

Status: implementation committed; Windows runtime verification deferred at owner's request until final testing. Phase 03 is not signed off. The earlier screenshot confirms the native window opened, but Rust lockfile, UI/GST/PDF regression checks and full desktop acceptance remain open.

## Scope

A single pnpm command starts the original backend in its existing Python venv, waits for HTTP readiness, starts original Nuxt SSR with the same loopback API proxy, and launches the existing Tauri development shell. PostgreSQL remains the existing local service for this phase. No dependency/lockfile changes, database reset, migration shortcut, clinical or accounting behavior change, or new webview native API. The earlier three-terminal commands are retained.

The supervisor runs on Windows in the original backend venv. It uses a separate Windows Job Object with kill-on-close for each process tree. A pipe handshake prevents spawning descendants before job assignment. Workers bootstrap using the base CPython executable, then start the existing backend venv inside the assigned job; this avoids the Windows venv redirector spawning a child before job assignment. Occupied ports 8000 and 3000 are rejected instead of adopting existing services. The backend is asked to exit through its control pipe (Uvicorn graceful shutdown); the owned frontend and desktop development process trees are stopped on close or failure. A bounded shutdown falls back to job cleanup. No process-name-wide or port-wide kill, no administrator privileges, no automatic restart loop. If Windows rejects job assignment (e.g. host process constraints), the supervisor refuses to launch that worker. Do not distribute this as the standalone application.

Existing startup behavior includes processing already-scheduled module operations. The supervisor deliberately does not run a new migration or install a module without operator approval. Before a schema upgrade use the existing backup and module-aware CLI; see phase-03-workflow-fixes.md. The missing GST tables are not resolved by this launcher. Use synthetic data only.

## Launch

Close the old desktop window and stop all three old development terminals manually. PostgreSQL must stay running. From repository root:

    git pull --ff-only origin main
    cd frontend
    pnpm run desktop:local

Prerequisites are the Phase 02 .env, venv, repaired module symlink, installed frontend dependencies, and Phase 03 Rust/Tauri CLI, MSVC tools and WebView2. The supervisor accepts only the development environment, local storage, and a local PostgreSQL URL. If Pango is installed somewhere other than C:\msys64\ucrt64\bin, set WEASYPRINT_DLL_DIRECTORIES before starting.

All output goes to the launch terminal. Closing the native window should return the development launcher and release its owned processes. Ctrl+C should do the same. If cargo tauri dev does not exit on window close, use Ctrl+C and report it. PostgreSQL is deliberately not stopped. When stopped, check ports with:

    Get-NetTCPConnection -State Listen -LocalPort 3000,8000 -ErrorAction SilentlyContinue

No rows expected for the managed services. Never kill other applications just because they use a matching port.

## Verification gate (deferred)

- Run portable probe tests: python -m unittest discover -s tools/desktop/tests -v
- Launch with only PostgreSQL running; verify login and both HTTP readiness endpoints.
- Close/reopen repeatedly; inspect both listeners and PostgreSQL status.
- Ctrl+C during frontend startup and Rust compilation; verify owned descendants terminate.
- Test occupied ports, unreachable database, failed job assignment and crashed frontend/backend. Confirm unrelated processes and PostgreSQL survive.
- Verify Uvicorn scheduler shutdown and no leaked worker processes.
- Preserve existing three-terminal mode and run all deferred Phase 03 tests.
- Commit generated Cargo.lock after Windows resolution; do not commit generated targets, local module manifest, environment secrets or patient data.

The code is not a packaged Rust sidecar or a production service manager. Embedded service distribution, PostgreSQL provisioning, production SSR and secure runtime storage remain later work.
