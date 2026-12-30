# Deferred acceptance and enhancement register

Owner requested continuing the development phases before hands-on testing.

| Item | State |
|---|---|
| Phase 1 repository analysis | Closed |
| Phase 2 native baseline and pnpm | Closed; upstream-style frontend tests 1245/1245, not full integration |
| Phase 3 native Tauri shell | Window observed; compilation/lockfile and acceptance still pending |
| Phase 3 GST hook lifecycle, appointment buttons, PDF action | Source committed; runtime verification pending |
| India GST module installation and configuration | Pending on local database; backup before applying |
| Automatic invoice draft generation | Initial opt-in single-session accepted-budget code; migration and acceptance pending; partial/multi-session and ambiguous manual billing excluded |
| Phase 4 managed backend/frontend lifecycle | Source committed; Windows acceptance pending |
| Phase 5 private PostgreSQL provisioning/lifecycle | Source committed; fresh-profile, isolation, migration and Windows lifecycle tests pending |
| Phase 6 frontend desktop compatibility | Initial source committed; print, download, navigation, profile isolation and upload acceptance pending; unsupported external workflows recorded |
| Phase 7 clinical, financial and module verification | Inventory and acceptance plan prepared; execution deferred; not verified |
| Phase 8 local storage, security and backup | Private-profile DPAPI, restricted ACL, backup sets, opt-in launch-time daily backup and isolated restore drill committed; Windows, recovery and security acceptance pending |
| Phase 9 Windows installer | Candidate build pipeline and installed runtime launcher committed; provenance/inventory checks and candidate artifact hash report added; reviewed runtime inputs, actual NSIS artifact, signature and clean-machine tests pending |
| Phase 10 final testing and delivery | In progress: initial CI findings addressed, Windows test workflow and acceptance runbook added; revalidation and release pending |

Do not mark an implemented phase as verified on the basis of a commit. The development build uses fictional records only. Outstanding tests and clinical/financial correctness checks are acceptance gates, not waived requirements.
