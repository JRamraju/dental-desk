# Phase 02 — Windows frontend test triage

Status: browser sign-in and dashboard confirmed by owner. Automated suite remains red.
Latest report: 233 test files, 162 passed, 71 failed; 909 of 938 collected tests passed, 29 failed. 60 files failed collection resolving relative imports through frontend/module_layers. Two further executed assertions explicitly failed reading files through that path. Do not treat the executed-test pass rate as coverage.

Git tracks frontend/module_layers as a symbolic link to ../backend/app/modules (mode 120000). Windows Git checkouts without symlink support can materialize this as a plain text file. Restore the tracked link using tools/desktop/repair-module-layers.ps1, preferably from an elevated PowerShell if needed. No module copy, test skips, or weakened authentication.

The secretFormsPost test used native path separators when comparing with POSIX-style expected paths; normalize separators only, leaving the password POST assertion intact.

After restoring the link, stop the dev frontend and regenerate the local manifest from frontend with node scripts/modules-json.mjs ./module_layers. This matches the upstream symlink-based layout for local tests. Run pnpm install --frozen-lockfile and pnpm exec vitest run --reporter=json --outputFile="$env:TEMP\dental-vitest-after-link.json" from frontend. Keep machine-specific modules.json uncommitted. Run the full suite, not only the failing tests, before closing Phase 02.

Remaining failures in billing, reminders, booking, timeline and treatment plans require retesting and diagnosis. The upstream npm lock contains the same reported versions of Nuxt UI 4.6.0, Nuxt Test Utils 3.23.0, Happy DOM 20.8.9 and Vitest 3.2.4. Node 22 is upstream's CI baseline; Node 26 is the owner's current environment. If failures persist, compare using Node 22 and the original lock, in an isolated checkout. No claims of test success from static changes. Do not use real patient data.

## After Windows symbolic-link repair

Report: 233 files, 219 passed and 14 failed. All 1,245 collected tests ran, 1,208 passed and 37 failed. No file-level collection errors in the JSON report. The password-form and missing-path assertions now pass.

The remaining 37 failures are in agenda (10), billing (5), media (2), online booking (5), patient timeline (2), and treatment plan (13). Several upstream tests use vi.stubGlobal for module composables. The original Linux CI tests run with no mounted module layers (see photoTaxonomyLabels.test.ts), but the local development manifest includes them and Nuxt's auto-import can supersede those stubs. This is a test-environment hypothesis, not a verified resolution of all remaining failures.

An explicit Vitest-only mode now omits Nuxt layer registration without changing the manifest on disk, explicit module imports, test selection, assertions, module metadata, production configuration, or the default full-layer test environment. Use from frontend in PowerShell:

```powershell
$env:DENTALPIN_VITEST_HOST_ONLY = '1'
pnpm exec vitest run tests/billing/invoiceApplyOnAccount.test.ts tests/agenda/homeReminders.test.ts tests/treatment_plan/diagnosisToPlan.test.ts
pnpm exec vitest run --reporter=json --outputFile="$env:TEMP\dental-vitest-ci-mode.json"
Remove-Item Env:DENTALPIN_VITEST_HOST_ONLY
```

Retain the full-layer result as integration evidence. Do not call Phase 02 complete on the basis of this static change; verify the CI-style run on Windows and independently investigate remaining full-layer failures. If CI-style failures persist, compare Node 22 and lockfile resolution in an isolated checkout. No tests skipped or assertions relaxed.
