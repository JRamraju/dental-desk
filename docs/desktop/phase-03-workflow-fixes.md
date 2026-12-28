# Phase 03 — User-reported appointment and billing issues

## GST schema error

The owner's desktop screenshot showed UndefinedTableError for india_gst_settings on invoice issue. Source inspection found IndiaGstModule.__init__ registered the optional module's hook during discovery. The module is auto_install=False and the normal upgrade targets only installed modules. Registration now occurs in on_activate, as in VeriFactu. This fixes the lifecycle defect; it does not itself create tables. Use the supported installer and migrations for Indian billing, never manufacture tables or disable compliance checks.

Close Tauri and stop both development services. From backend in PowerShell, first inspect:
```powershell
.\.venv\Scripts\python.exe -m app.cli modules info india_gst
.\.venv\Scripts\python.exe -m app.cli db backup --skip-storage
```
Ensure the backup succeeds; store it securely, not in Git. If uninstalled, schedule:
```powershell
.\.venv\Scripts\python.exe -m app.cli modules install india_gst
```
If installed, run the module-aware upgrade:
```powershell
.\.venv\Scripts\python.exe -m app.cli db upgrade
```
Restart the original uvicorn process manually so pending module installation runs. Inspect module info again and require installed state before testing GST invoice issuing. If errored, stop and inspect logs and modules doctor. Do not force install, drop/reset the database, stamp revisions, or change country to avoid the hook. Configure actual clinic GST registration/state as applicable in Settings. Verify on synthetic data only; don't repeatedly submit a potentially issued invoice without reloading and checking its current state.

## Appointment controls

Week/day calendar actions no longer depend on hover opacity; compact pencil and status buttons reserve space in the top text row. The edit dialog also exposes the existing transition menu. Form Save and status changes remain separate; existing transition validation, destructive confirmation, and completion follow-up are preserved. Terminal status cannot be changed through the existing menu. Very short or crowded cards may still require opening the edit dialog; verify at 64% zoom and in WebView2. The edit dialog Save icon reflects edit rather than create mode.

## PDF action

Existing invoice download endpoint supports both draft (watermarked) and issued PDFs. Move Download PDF into the primary invoice actions while retaining existing billing.read authorization and authenticated blob download. This does not issue a draft, record payment or change tax calculations. Validate an actual PDF download inside WebView2. Windows print and file-save behavior still needs acceptance testing.

## Automatic invoice generation — outstanding

Do not create fiscal documents simply from appointment status. The planned follow-up is to create a reviewable draft for explicitly billable completed treatment sessions, using existing quote/budget pricing and invoice rules. Need durable session/budget-item links, prevention of duplicate billing across manual and automatic invoices, transactional concurrency and handling of partial treatments/instalments. Existing approved-budget and manual invoice paths remain available; no automatic invoice creation is implemented in this batch. User requested automatic creation and a direct PDF button; only the latter is implemented here.

## Verification

Added GST lifecycle regression test. Existing frontend unit suite and Windows UI/PDF checks must be rerun; source changes have not been compiled or executed on owner's laptop. No tests suppressed. The desktop screenshot confirms the native window opened; Phase 03 remains open pending acceptance.
