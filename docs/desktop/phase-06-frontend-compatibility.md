# Phase 06 — Desktop frontend compatibility

Status: initial source changes committed; Windows compilation and acceptance deferred at owner's request. Original Nuxt SSR, screens, clinical data and authorization remain in place.

## Desktop changes

- Windows menu: File / Print page, Refresh and Close. Print invokes the existing webview page print function; browser accelerators and zoom enabled. Use the invoice/prescription PDF rather than printing the dashboard for formal clinical/financial documents. Actual printers and layout need testing.
- Same-origin HTTP and blob downloads permitted in the native download handler. External, file, data and opaque blob origins rejected. No custom download path and no automatic opening of downloaded patient files. WebView2 save prompt, completion and cancellation must be verified on Windows.
- Invoice downloads retain existing authenticated API and filename; blob URLs are retained for 60 seconds to avoid immediate revocation. The earlier primary PDF action remains. Desktop prescription downloads use a download anchor instead of blocked blob popups; browser prescription preview is unchanged. PDF generation still belongs to the backend and requires its original permissions.
- Desktop startup adds a non-privileged UI marker and Dental Desk document title; original icon, license, in-app brand assets and upstream UI are retained. Not a full rebrand.
- Separate WebView2 data directory for managed private database mode; existing mode keeps original profile. Prevents reusing the existing mode's cookie/local-storage profile. Manual attach mode always uses existing profile unless explicitly configured. Switching browser-based profiles on the same URL still needs a separate sign-in. Do not launch multiple modes simultaneously.
- Documentation HTTPS links to docs.dentalpin.com (default port, no credentials/query/fragment) can open in the system browser through a Rust-only opener call. No frontend plugin initialization, shell/filesystem permissions or arbitrary native invocation. Other popup URLs remain blocked. Public patient links, WhatsApp tray/sequence, payment provider redirects, tel/mailto and custom documentation origins are NOT implemented desktop integrations in this batch. Do not forward patient links or tokens automatically. Browser mode remains available.
- Existing file input and authenticated upload APIs are unchanged; native file chooser, image attachments and exports require acceptance testing. Supported local workflows should work without internet after dependencies are installed; external integrations and first installation are not offline.

## Verification gate (deferred)

From frontend: cargo fmt --manifest-path src-tauri/Cargo.toml --check; cargo test --manifest-path src-tauri/Cargo.toml. Includes application origin, blob download and external help allowlist tests. Cargo.lock must be generated and committed on Windows (new pinned Rust opener dependency 2.7.3; no JS dependency changes).

Test actual invoice draft/issued PDF, prescription PDF, PDF print in default Windows PDF viewer, current-page print, print cancellation, filename, long/large files, duplicate download, CSV/backup export, image upload, cancel file chooser, documents/consent/media and keyboard/resize. Verify authorization and access auditing unchanged. Test private and existing WebView2 profile isolation and blocked navigation. Exercise external documentation on request and report blocked workflows. Test local workflows disconnected from internet; do not mark cloud functions offline-capable. Use fictional data.

Automatic invoice creation from completed treatments is still outstanding (see phase-03-workflow-fixes.md). It requires transaction-safe duplicate prevention, pricing sources and explicit issue approval. GST module installation and earlier full-layer/backend tests still pending. This phase is a limited desktop compatibility implementation, not comprehensive verification.
