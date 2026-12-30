# Phase 09 — Windows installer candidate

Status: initial packaging source committed. NO installer executable has been built or tested. This is a candidate build pipeline, not a deliverable for clinical use.

## Packaging approach

Windows x64 per-user NSIS via Tauri, separate identifier com.dentaldesk.installed; offline WebView2 installer option. Original Nuxt SSR output, Python/FastAPI application + dependencies, PostgreSQL binaries, Pango DLLs and redistribution notices staged as resources/runtime. No Node/pnpm/Rust/Cargo/Python/PostgreSQL installation should be needed on the target once a successful candidate is built. Build machine needs the existing development toolchain, Rust MSVC, Tauri CLI, uv, pnpm, at least 8 GiB available build heap, and all reviewed runtime inputs. Windows PowerShell and system DLLs remain OS dependencies. Native runtime redistributable dependencies and fonts must be supplied/reviewed and verified on a clean machine.

The installed executable is an outer launcher and the same executable opens the managed shell only after FastAPI and Nuxt readiness. First launch initializes a separate %LOCALAPPDATA%\DentalDesk\installed-profile using original migrations, no developer DB or demo seed. Profile retains DPAPI keys, PostgreSQL data, attachments and backups outside the install directory. Existing private-development and backend/.env are not imported. Uses original private-profile security/lifecycle implementation. Installed server still uses local development-mode HTTP cookie behavior; production security acceptance remains outstanding. No dynamic third-party module builds; built-in layers baked in, runtime module activation unchanged.

## Required input directory (outside repo)

Provide a reviewed x64 runtime distribution for each of:

- python/ full relocatable CPython 3.11 (python.exe, standard library and DLLs, no venv redirector or embeddable _pth restrictions)
- node/ Node 22 Windows distribution
- postgres/ full matching portable Windows PostgreSQL distribution (bin, lib, share; NOT a data directory)
- pango/ complete WeasyPrint-compatible Windows DLL runtime and dependencies, with bin/libpango-1.0-0.dll
- notices/ redistribution and third-party notices, including applicable source obligations

Create runtime-inputs.json with architecture "x86_64", reviewed_redistribution true only after review, sources mapping with one object per input (origin, version, source_sha256 and review_notes; the supplied digest identifies the reviewed original distribution), and files mapping each of the five directory names to a map of relative POSIX path -> SHA-256 for every file. The build verifies the exact inventory; no runtime archives are fetched or provided by this commit. Source and binary redistribution/licensing review is a release gate; review Python/Node/PostgreSQL/Pango and all npm/Python/Rust dependency notices. Do not copy existing installed PostgreSQL data or site-specific env files.

## Build

On a clean committed checkout with repaired module symlink, installed build tools and vetted inputs:

    cd frontend
    pnpm run desktop:installer "D:\reviewed-dental-runtimes"

The script stages runtime assets, uses uv.lock with hash-checked binary wheels and pnpm-lock.yaml for Nuxt, performs a PDF import/render smoke check, then runs Tauri with the installer config and installed-runtime feature. Source is copied by git archive; staging is ignored by Git. Build fails on missing provenance, non-regular runtime files, occupied staging directory, unresolved wheels, failed build, or unexpected tracked/untracked non-ignored source changes. The staged Node 22 is placed first on the build PATH. A successful build must produce exactly one new or modified nonempty NSIS executable; installer-stage/build-report.json records release, relative artifact path, bytes and SHA-256. This is an integrity record, not a signature or proof of successful installation. Normal development config retains its packaging block. Tauri NSIS may download build tools and WebView2 offline redistributable at build time. Artifact location is under frontend/src-tauri/target/x86_64-pc-windows-msvc/release/bundle/nsis if the build succeeds. Sign the final installer using a reviewed release certificate; unsigned candidates are for isolated test only. Do not upload runtime payload, patient records or credentials to Git.

## Update and maintenance

Install into per-user application directory, keep data separate. Normal launch refuses a changed release ID until an explicit maintenance upgrade. Close app, verify correct target profile, review release/backup, then launch installed executable with --upgrade; it backs up and applies original module-aware migration, records release only on success. No automatic major-version PostgreSQL upgrade or schema downgrade. --backup, --verify, --restore-check, --auto-backup-on/off are candidate maintenance arguments. No silent import or delete of clinic data. Confirm NSIS shortcut, update and uninstall behavior experimentally; uninstall must never delete the external profile. Error UI is generic; detailed protected diagnostics and accessible maintenance UI still need work. Force-terminating the outer process can leave children or PostgreSQL; clean shutdown/recovery is an acceptance gate.

## Deferred release gate

Build a real installer with reviewed runtimes. Verify Rust lockfile and compilation; verify clean Windows VM without build tools, runtime relocation, startup/first clinic setup, all modules, India GST migration and opt-in automatic invoice tests, PDF font output, printing, uploads and offline local workflows. Verify app close/crash recovery, occupied ports, no stale processes, login profile isolation, update/downgrade prevention, backup/restore, ACL and DPAPI, uninstaller preserving data, Start Menu and optional desktop shortcut. Test external integrations separately. Code signing, inventory/SBOM, security review, complete recovery and packaging acceptance remain pending.
