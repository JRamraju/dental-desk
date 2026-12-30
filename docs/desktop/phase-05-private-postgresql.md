# Phase 05 — Private local PostgreSQL development profile

Status: implementation committed; owner deferred Windows execution and acceptance.

## Two modes

- Existing: pnpm run desktop:local. Uses backend/.env and the separately running PostgreSQL service exactly as before.
- Private: pnpm run desktop:private. Uses a dedicated new PostgreSQL cluster under %LOCALAPPDATA%\DentalDesk\private-development, port 55432, bound to 127.0.0.1. The launcher starts/stops the cluster around the managed FastAPI/Nuxt/Tauri lifecycle. No existing Windows service is stopped or modified. No old database or files are copied.

Private profile uses the installed PostgreSQL binaries, not a bundled runtime yet. All tools must come from the same bin directory. The cluster's PG_VERSION must match the server binary major. Upstream deployment uses PostgreSQL 15; compatibility with the owner's installed major requires testing. Major version upgrade is an explicit later migration, never re-init.

## Initial setup (once, optional, separate empty database)

From frontend after pulling main, close existing desktop/backend/frontend processes. Existing PostgreSQL service on 5432 can stay running. If postgres.exe is not on PATH, set the exact installed bin path, for example:

    $env:DENTAL_DESK_PG_BIN = 'C:\Program Files\PostgreSQL\19\bin'
    pnpm run desktop:private:init

Init creates a NEW profile directory exclusively, runs initdb with UTF-8, C locale and SCRAM authentication, generates different admin/application passwords and app signing keys, and creates a non-superuser database owner. It applies the original module-aware db upgrade to the new DB only. No demo seed, no automatic India GST install. A first launch may present clinic setup; configure fictional data. If installation fails, keep the partial profile and logs for investigation. No automatic delete, overwrite or reset.

## Normal start and stop

    pnpm run desktop:private

The profile lock prevents simultaneous managed profile operations. The launcher refuses an already-running/inaccessible private cluster or occupied port 55432, verifies the server binary major, authenticates as the expected non-superuser and checks database identity. FastAPI receives the private configuration through an isolated process environment; backend/.env is intentionally not read in this mode. No DB passwords are forwarded to Nuxt/Tauri. Existing login cookies may become invalid when switching databases on the same origin; sign in again.

Closing the desktop normally stops the supervisor-owned web services, then uses pg_ctl fast shutdown for its dedicated cluster. PostgreSQL fast shutdown rolls back open transactions and performs orderly shutdown. An abrupt supervisor kill/power loss can leave PostgreSQL running or require crash recovery; do not kill processes or delete postmaster.pid. Inspect with matching `pg_ctl -D "<private data dir>" status`. If recovery is needed, verify the cluster path and stop that specific cluster manually before launching again. Never stop the ordinary service on 5432.

## Explicit schema upgrade

Close the application first, then:

    pnpm run desktop:private:upgrade

This starts only the private cluster, runs the existing db backup (database plus storage) and requires success before module-aware upgrade. Normal application launch does not initiate a new schema upgrade. Already-scheduled module operations still run at backend startup as in upstream. India GST remains an optional module; the earlier GST fix/installation/configuration and invoice acceptance are still outstanding.

## Acceptance (deferred)

- Run portable tests: python -m unittest discover -s tools/desktop/tests -v
- On Windows verify initdb, non-superuser migrations, fresh setup, local login and all schema branches. Check locale/sorting and PDF behavior.
- Check port 55432 listens on loopback only, SCRAM required, role has no cluster superuser or database creation rights.
- Verify existing database, service, backend/.env and existing uploads unchanged.
- Start/close/reopen, Ctrl+C, occupied port, duplicate launcher, failed initialization, interrupted migration, abrupt termination/recovery and version mismatch.
- Verify explicit backup/upgrade, restore drill into an isolated database and module lifecycle (including India GST).
- Verify profile ACLs restrict other Windows accounts, secret handling, disk-full behavior, backups, installer packaging and log redaction in later phases.

Phase 8 supersedes plaintext profile.json: new private profiles use Windows current-user DPAPI profile.dpapi; legacy profiles are migrated on their next managed operation. See phase-08-security-backup.md. Do not share that file, SQL logs, backup files or patient data. Use synthetic data only. Windows ACL and DPAPI implementation require acceptance testing; packaged PostgreSQL runtime, installer and upgrade strategy are later tasks. This is not production-ready.
