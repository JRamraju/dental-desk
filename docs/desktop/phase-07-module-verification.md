# Phase 07 — Module coverage and automatic invoice draft workflow

Status: source inventory and initial workflow committed. Runtime verification deferred at owner's request. Source presence does not establish that a module is verified.

## Automatic invoice drafts

Admin can opt in through Settings → Billing preferences → Automatic visit invoice drafts. Default OFF. A transactional event is published after a marked-completed treatment on an active plan finishes its sole session during appointment completion. The handler requires the same clinic, patient and accepted/completed budget, explicit linked treatment lines, untouched invoice quantities, positive earned amount equal to the quote's ex-tax net amount, and no ambiguous prior billing. Existing free-form or unlinked invoices for that patient and any prior invoice for the same treatment cause a conservative skip. Multi-session, cancelled, non-active, zero-price, unlinked and mismatched cases remain manual. Multiple eligible treatments in a visit may create separate drafts. No retrospective backfill.

Existing budget lock and InvoiceService.create_from_budget supply discount, VAT, quantities and draft history; bil_0008 adds a source session ID plus unique clinic/session index (including soft-deleted drafts). No invoice number, payment, email or fiscal issue occurs automatically. Staff review the draft in Invoices, issue explicitly, then Download PDF. Draft PDF is watermarked. Manual budget invoicing uses the same quantity accounting. Arbitrary free-text/manual future invoices cannot be automatically matched or prevented; verify no duplicate charges before issue. Unexpected transactional failure rolls back completion, consistent with the transactional event bus. No new external dependency.

## Upgrade before running

Stop the app and services; take a verified backup. Existing DB: from backend run the original db backup and db upgrade (after review). Private DB: from frontend run pnpm run desktop:private:upgrade. New profiles use original module-aware initialization. Never run blanket upgrade heads against clinic data or reset/stamp the DB. India GST installation/configuration remains a separate acceptance gate. Use fictional data only.

## Inventory

The repository contains 63 module packages and 56 frontend layers. Dedicated test-file counts exclude shared/top-level tests and are not pass counts. Availability depends on install state, permissions, country and integrations.

| Module package | Nuxt layer | Dedicated backend test files | Runtime |
|---|---|---:|---|
| accounting_export | Yes | 2 | Pending |
| activity_journal | Yes | 3 | Pending |
| agenda | Yes | 0 | Pending |
| billing | Yes | 40 | Pending |
| budget | Yes | 4 | Pending |
| catalog | Yes | 0 | Pending |
| clinical_notes | Yes | 0 | Pending |
| contacts | Yes | 2 | Pending |
| copilot | Yes | 1 | Pending |
| documents | Yes | 14 | Pending |
| expenses | Yes | 3 | Pending |
| gdpr | Yes | 5 | Pending |
| imaging_ai | Yes | 2 | Pending |
| imaging_viewer | Yes | 6 | Pending |
| india_gst | Yes | 18 | Pending |
| integrations | No | 11 | Pending |
| inventory | Yes | 5 | Pending |
| inventory_reorder | No | 2 | Pending |
| lab_orders | Yes | 3 | Pending |
| leads | Yes | 9 | Pending |
| media | Yes | 4 | Pending |
| medical_reference | Yes | 4 | Pending |
| medication_catalog | Yes | 2 | Pending |
| migration_import | Yes | 26 | Pending |
| nav_online | Yes | 6 | Pending |
| notifications | Yes | 30 | Pending |
| odontogram | Yes | 0 | Pending |
| online_booking | Yes | 21 | Pending |
| orthodontics | Yes | 4 | Pending |
| patient_intake | No | 3 | Pending |
| patient_relationships | Yes | 3 | Pending |
| patient_segments | Yes | 3 | Pending |
| patient_timeline | Yes | 0 | Pending |
| patients | Yes | 6 | Pending |
| patients_clinical | Yes | 5 | Pending |
| payment_gateways | No | 8 | Pending |
| payments | Yes | 8 | Pending |
| payroll | Yes | 2 | Pending |
| periodontogram | Yes | 4 | Pending |
| prescriptions | Yes | 6 | Pending |
| purchase_orders | Yes | 6 | Pending |
| razorpay | Yes | 5 | Pending |
| recall_reminders | Yes | 2 | Pending |
| recalls | Yes | 18 | Pending |
| reports | Yes | 14 | Pending |
| schedules | Yes | 6 | Pending |
| sdi_it | Yes | 10 | Pending |
| sistema_ts | Yes | 8 | Pending |
| sms_gateway | Yes | 2 | Pending |
| staff_attendance | Yes | 3 | Pending |
| staff_tasks | Yes | 5 | Pending |
| supplier_items | No | 2 | Pending |
| supplier_ratings | No | 2 | Pending |
| suppliers | No | 2 | Pending |
| telephony | Yes | 4 | Pending |
| treasury | Yes | 2 | Pending |
| treatment_consumables | Yes | 3 | Pending |
| treatment_plan | Yes | 0 | Pending |
| verifactu | Yes | 15 | Pending |
| whatsapp_evolution | Yes | 4 | Pending |
| whatsapp_kapso | Yes | 5 | Pending |
| whatsapp_manual | Yes | 2 | Pending |
| whatsapp_webhook | Yes | 3 | Pending |

## Verification gate

Backend pytest fixtures create and DROP tables on DATABASE_URL. NEVER run them on an existing or private clinic DB. Configure a separate disposable test cluster/database with isolated storage, fake secrets and disabled integrations; review upstream CI and privileges for Alembic scratch DB tests. Run GST activation, billing migration parity, automatic opt-in/replay, manual budget invoices, price mismatch, and all original backend checks. Add end-to-end appointment completion, multiple items, cancelled and partial sessions, concurrent manual/auto attempts, void/edit replay, quote versions, clinic isolation, tax/discount and PDF tests before sign-off. Run full-layer frontend and upstream-style unit tests, typecheck, lint, Rust tests, launcher tests. Record actual results. Exercise each active module with synthetic data; mark internet-dependent or country-gated integrations not applicable where appropriate.

Earlier GST installation, UI changes, Phase 4/5 lifecycle, Phase 6 compilation/printing/download, external-link gaps, secrets, backup and installer tests remain open.
