# Phase 08 — Private-profile security, backup and recovery

Status: source implementation, Windows acceptance deferred. Applies to the opt-in private PostgreSQL mode, not the existing service/backend/.env. Use synthetic records only.

## Protection

The private directory is %LOCALAPPDATA%\DentalDesk\private-development. A Windows ACL grants the current user and SYSTEM full control, with inheritance disabled on the profile root. Newly created files inherit the restricted ACL. An existing Phase 5 plaintext profile gets a reparse-point check and descendant ACL reset before migration. DPAPI encrypts generated DB credentials and application signing/MFA keys to profile.dpapi for the current Windows user. Legacy profile.json is removed only after a verified encrypted round trip; keys are preserved. This is not secure erasure of previously written plaintext. DPAPI does not protect against malware running as the same user or administrators; loss of the original Windows account can make the credentials unrecoverable.

Database files, storage and DB/attachment backup archives are **not encrypted** by DPAPI. Use BitLocker/device encryption and protected off-device backups before real data. Verify inherited permissions and Windows account recovery. Browser profile, existing database/service, existing backend/.env, log redaction, and production/clinical privacy compliance are outside this initial hardening scope.

## Commands (frontend, with app closed)

    pnpm run desktop:private:backup
    pnpm run desktop:private:verify
    pnpm run desktop:private:restore-check
    pnpm run desktop:private:auto-backup-on
    pnpm run desktop:private:auto-backup-off

Backups use the original module-aware CLI while the private app is stopped and its dedicated DB is running under the profile lock. Each unique `backup-sets/<timestamp>-<id>` directory contains database.dump, storage.tar.gz, profile.dpapi and manifest.json with SHA-256 hashes. Archive inspection rejects links, traversal, Windows reserved paths and duplicate case-insensitive names. pg_restore --list checks the archive catalog, not complete recoverability. Verification checks the latest completed set. Incomplete sets remain for inspection, never silently published. No automatic deletion across backup sets. Monitor free disk space and implement a reviewed retention/off-device plan.

Automatic backup is opt-in; runs before the next private launch if there is no completed backup or it is at least 24 hours old. It does not run while the app is closed and does not interrupt a running clinic. Backup failure blocks that launch; inspect local errors. The explicit private upgrade command requires a backup set first.

## Restore drill

restore-check verifies the latest local backup and matching PostgreSQL major version; creates a uniquely named `dd_recovery_<id>` database in the private cluster and extracts regular files to a separate recovery directory. No --clean, DROP, replacement or live database promotion. It uses the existing app role and transaction-scoped pg_restore. It leaves recovered DB and files for inspection; failed drills may leave partial recovery artifacts. Do not run from untrusted or tampered backups. No automatic switch to recovered data, deletion of drill artifacts, full disaster-recovery or cross-account migration. A reviewed recovery/promotion procedure and portable encrypted key export remain needed.

## Acceptance

Run portable tests in tools/desktop/tests, Windows DPAPI round-trip and wrong-account denial, ACL inheritance and legacy credential preservation, backup with DB and file content, checksum corruption, archive path traversal, disk-full and interrupted backup, restore drill and record/attachment comparison, login/session and MFA after migration, launch-time schedule toggle, failed startup and port/cluster isolation. Test device/account-loss recovery with a separately secured portable recovery process before using real data. No tests or Windows runtime execution claimed by this commit.
