# Phase 03 — Tauri native development shell

Status: implementation committed; Windows compilation, native window and acceptance checks pending.

## Scope and design

Preserve the pinned DentalPin frontend (Nuxt SSR), FastAPI, PostgreSQL, authentication cookies and existing workflows. The Windows Tauri 2/Rust shell opens exactly http://127.0.0.1:3000 in WebView2. The original Nitro proxy forwards /api/v1 to 127.0.0.1:8000. No Vue component, backend module, database schema, npm lockfile or pnpm dependency has been changed. No browser-side Tauri APIs, plugins, native commands or remote capabilities are registered. Native window uses the upstream favicon (ICO conversion); maximized by default and normal Windows resize/minimize/close controls. Top-level navigation is restricted to the application origin, and popup windows are denied. This is a deliberately limited development shell, not a security boundary for all web requests. External links, popup-based PDF printing, exports and OS integration require Phase 06 testing and controlled handling. Use fictional patient data only.

The shell expects separate, already running backend and frontend processes. It does not own, terminate or install those services. Service supervision, private local database provisioning, production SSR packaging and standalone installer are later phases. Tauri bundling is disabled and the CLI production-build hook rejects release builds until packaging is implemented. Do not distribute this development executable.

## Windows prerequisites

Rust MSVC toolchain, Microsoft C++ Build Tools (Desktop development with C++, Windows SDK) and WebView2 runtime. The owner's Rust version 1.101.0 exceeds the pinned Tauri minimum 1.92. Install the CLI once:

```powershell
rustc -vV
cargo install tauri-cli --version 2.13.1 --locked
cargo tauri --version
```

Official references:
- https://v2.tauri.app/start/prerequisites/
- https://v2.tauri.app/reference/config/
- https://v2.tauri.app/reference/cli/
- https://docs.rs/tauri/2.13.1/tauri/webview/struct.WebviewWindowBuilder.html

## Run (three terminals, ordinary PowerShell)

1. Start the original backend as in Phase 02 (no database reseed or migration reset). PostgreSQL must already be running.

```powershell
cd backend
$env:WEASYPRINT_DLL_DIRECTORIES = 'C:\msys64\ucrt64\bin'
$env:FORWARDED_ALLOW_IPS = '127.0.0.1,::1'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

2. From frontend, stop any existing Nuxt dev instance first, then:

```powershell
pnpm run desktop:frontend
```

The helper checks readiness, module symlink, existing dependencies and free port, regenerates the local manifest, and applies the same-origin config. Leave it running. If dependencies are missing, install with pnpm install --frozen-lockfile. The manifest remains a local modification.

3. From frontend in a third terminal:

```powershell
pnpm run desktop:dev
```

First Rust resolution/compilation requires network access. The shell uses the installed cargo-tauri CLI rather than adding JavaScript dependencies to the verified Phase 02 lockfile. Cargo generates frontend/src-tauri/Cargo.lock on the first successful resolution. Commit that lockfile after verification. Do not commit target or generated schemas. No administrator rights needed for routine launch.

## Verification gate

- Run cargo fmt --check --manifest-path src-tauri/Cargo.toml and cargo test --manifest-path src-tauri/Cargo.toml from frontend. Both origin-policy tests must pass.
- Native Dental Desk window opens (no browser tabs/address bar), can minimize, maximize, resize, and close.
- Sign in again in WebView2 (separate browser profile); dashboard, patient list, existing fictional patient, appointments, odontogram, billing and logout work. Refresh keeps the expected session; no credentials are logged.
- Closing the desktop window leaves Nuxt and FastAPI running; reopening succeeds. Stop services manually when finished.
- Record failures, including external links and popup/print behavior. Earlier full-layer and backend automation remain outstanding; no production-readiness claim.
- Once verified, commit only the generated Cargo.lock and any reviewed fixes. Keep frontend/modules.json, backend/.env, node_modules, .venv and target out of commits.

The desktop-only launcher configuration is a decision for this phase, not the final packaged architecture.

## Readiness troubleshooting

Owner's first launch: Nuxt compiled with all 56 layers, Tauri CLI 2.13.1 ran, backend readiness request succeeded, but the first Nuxt setup API request timed out at 15 seconds before cargo tauri dev. The exact cause is not established. The launcher now checks both listeners are loopback-only, checks backend readiness and the direct backend setup API separately, and retries the Nuxt proxy check with a longer per-attempt timeout. Local readiness requests bypass system proxy settings and do not follow redirects. HTTP 200 JSON remains mandatory; failed checks do not launch the desktop. No application source, authentication, ports or dependency changes. Keep both services running in separate terminals.

If a check fails, run these in another ordinary PowerShell (no credentials required):

```powershell
curl.exe --noproxy "*" --max-time 30 -i http://127.0.0.1:8000/api/v1/auth/setup/status
curl.exe --noproxy "*" --max-time 60 -i http://127.0.0.1:3000/api/v1/auth/setup/status
```

Inspect the corresponding FastAPI and Nuxt logs. Do not share tokens or cookies. The Windows retry implementation still needs runtime verification.
