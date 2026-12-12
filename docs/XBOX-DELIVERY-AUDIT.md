# Xbox delivery audit — ViceCitySaves 0.8.4

The reported failure was the whole edited save not appearing after the app's Xbox cloud / Send back flow. No physical Xbox or signed-in account is available in the build environment. This audit therefore separates source completeness, a reproducible delivery defect, and the remaining hardware check.

## Upstream completeness

The baseline is Save Garage **1.57.0**, commit `381f458fe8096cbaddc3eef4947fb0f0f3eeedd1`. Before this fix, `engine/xbox_cloud/`, `xboxsave.py`, `platforms.py`, `encsave.py`, `inproc.py`, `slotreuse.py`, `bootstrap.py`, `vendor/poc/` and `requirements.txt` matched that upstream revision. The transfer failure was not evidence of an omitted Xbox merge.

`packaging/upstream/save-garage-1.57.0.json` records all 787 files under `engine/`, `ui/`, `vendor/`, plus `requirements.txt`, with SHA-256 hashes and Python definition inventories. The baseline contains 163 engine files, 609 UI files, 14 vendor files and the requirements file. `reviewed-changes.json` records the exact hash and reason for each of the 31 intentional differences. Every original runtime file remains, and modified engine modules retain every upstream top-level definition and class method.

Run `python scripts/audit_upstream_engine.py` from a checkout or source ZIP. It requires neither Git nor an account. Missing files, unreviewed changes, upstream metadata drift or removed Python definitions stop the build. PowerShell/batch line endings are normalized exactly where Git permits CRLF; binary and vendor files are not normalized. Hash and definition checks establish completeness, not behavioral equivalence of modified code; regression tests cover those changes.

The installed package is checked separately: all compiled engine modules must exist in its PyInstaller archive, and the UI, vendor, worker and Xbox Windows broker resources must match the audited source. The same audit is bundled inside the app and published alongside the installer. Official release credentials are not part of this baseline or this fork.

## Reproduced defect

Upstream 1.57.0 verifies uploaded bytes while holding the cloud lock, marks the journal `cloud_verified`, then releases the lock in a `finally` block. If `DELETE /lock?newSavesUploaded=true` fails, it records `lock_release_failed` but still returns success. The controller and UI consequently report a completed send with the release unconfirmed.

Fault injection reproduced `outcome=verified`, `cloud_verified=true`, `lock_release_failed=true` and a still-held synthetic lock. The current upstream main was also inspected; this release remains pinned to 1.57.0, rather than silently incorporating later unrelated changes.

## Corrected delivery sequence

1. Retain upstream account checks, ASAV authentication, matching Save Game Header, stable pre-upload backup, ETag checks, atom upload and manifest update.
2. Verify each uploaded file while the lock is held.
3. Require acknowledged lock release with the service's existing `newSavesUploaded` notification. Its existing persistent lock receipt and retry protocol remain in use.
4. Download a new complete snapshot after release, requiring stable manifests/indexes and exact file hashes, including untouched files.
5. Only then report verified success and adopt the fresh snapshot for subsequent edits.

A release failure becomes `xbox_finalize_pending`; a failed final download becomes `xbox_verify_pending`. Neither is success. `Finish cloud handoff` first checks account/game and every intended cloud reference and byte. It then releases a remembered lock, or obtains/releases a new lock if an old release has no receipt, and verifies a fresh snapshot. It never calls the atom writer or save-index updater. Changed remote contents stop recovery. `Check cloud copy` only reads and rechecks manifests to detect concurrent sync.

The editor’s **Send to Xbox** action appears in the saved-edits bubble after a successful local save. It is absent while edits are unsaved, disappears after a completed send and retains the existing upload confirmation. The dedicated Send back screen keeps cloud verification and recovery available.

The app recovers the latest applicable journal after confirming the account, including old false-success journals with a recorded release failure. Pre-send backups and existing user data are kept. Exact save slots and timestamps make the result inspectable. Cloud bytes matching a receipt are not proof that the console has loaded them.

## Regression coverage

`tests/test_xbox_delivery.py` covers successful event ordering, release failures, final-snapshot failures, app restart with a legacy journal, recovery without rewriting, repeat recovery, cloud mutation during/after verification, mismatched accounts, backup restoration, preserved receipts after no-change refusal, and UI actions/status. The existing Xbox suite additionally covers ASAV/header encoding, platform conversion, account isolation, broker errors, locks/retries/cancellation, save placement, concurrent changes, incremental sending, and inventory/outfit edits reaching cloud storage.

`tools/check_xbox_delivery.py` renders the production flow and visual shell with synthetic states at five widths, checks pending/success/changed statuses, executes the read-only action, and verifies that cancelling handoff confirmation sends nothing. It never connects to an Xbox account.

`tools/check_xbox_save_bar.py` uses the real editor and save APIs with synthetic cloud storage to verify failed/successful saving, the single button in the bubble, navigation, five widths, editing again, cancelling, and a confirmed send whose cloud bytes contain the edited value.

The Windows workflow runs the full Xbox suite as well as existing custom-feature regressions, builds the installer, verifies the installed module/resource inventory, launches the actual executable and native desktop window, edits and reopens synthetic saves, and checks upgrade/uninstall data preservation. Published reports explicitly record `physical_console_tested: false`.

## Remaining console check

Install the new build, confirm the same account, open Send back, finish any pending handoff and check the cloud receipt. After Xbox syncs, load the listed manual save or autosave. If the cloud has changed, download its current state before editing. A successful cloud read-back alone must not be described as a verified in-game result.
