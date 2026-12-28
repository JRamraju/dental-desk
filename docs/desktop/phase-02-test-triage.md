# Phase 02 — Windows frontend test triage

Status: browser sign-in and dashboard confirmed by owner. Automated suite remains red.
Latest report: 233 test files, 162 passed, 71 failed; 909 of 938 collected tests passed, 29 failed. 60 files failed collection resolving relative imports through frontend/module_layers. Two further executed assertions explicitly failed reading files through that path. Do not treat the executed-test pass rate as coverage.

Git tracks frontend/module_layers as a symbolic link to ../backend/app/modules (mode 120000). Windows Git checkouts without symlink support can materialize this as a plain text file. Restore the tracked link using tools/desktop/repair-module-layers.ps1, preferably from an elevated PowerShell if needed. No module copy, test skips, or weakened authentication.

The secretFormsPost test used native path separators when comparing with POSIX-style expected paths; normalize separators only, leaving the password POST assertion intact.

After restoring the link, stop the dev frontend and regenerate the local manifest from frontend with node scripts/modules-json.mjs ./module_layers. This matches the upstream symlink-based layout for local tests. Run pnpm install --frozen-lockfile and pnpm exec vitest run --reporter=json --outputFile="$env:TEMP\dental-vitest-after-link.json" from frontend. Keep machine-specific modules.json uncommitted. Run the full suite, not only the failing tests, before closing Phase 02.

Remaining failures in billing, reminders, booking, timeline and treatment plans require retesting and diagnosis. The upstream npm lock contains the same reported versions of Nuxt UI 4.6.0, Nuxt Test Utils 3.23.0, Happy DOM 20.8.9 and Vitest 3.2.4. Node 22 is upstream's CI baseline; Node 26 is the owner's current environment. If failures persist, compare using Node 22 and the original lock, in an isolated checkout. No claims of test success from static changes. Do not use real patient data.
