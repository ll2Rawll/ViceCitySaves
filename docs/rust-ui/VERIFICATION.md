# Verification, performance and Windows delivery

This is the acceptance plan for the native rewrite. It does not claim that a native
application exists yet. Execution results belong in a dated report with the exact
commit, fixture, platform and command. A source audit is not a passing runtime test.

## 1. Baseline before replacement

- Freeze baseline `d847c4a6`; record source fingerprints with the inventory tool.
- Preserve the existing Python regression suite and take a baseline run before any
  engine-adjacent changes. Record pre-existing failures rather than weakening assertions.
- Capture reference request/response and user-action sequences from synthetic saves.
  Use isolated data directories, no account credentials or console connections.
- Record old UI behavior for all parity-ledger rows, including errors and hidden
  options. Use existing headless browser checks for the reference UI only.
- Measure the old Windows application on the same hardware/build mode/fixtures that
  will measure the new app. Linux browser measurements cannot prove Windows speedups.
- Separate frontend time, Python processing time, network time and model loading.
  A faster UI does not imply faster encryption or a faster console transfer.

The current workspace is Linux and has no Rust toolchain in PATH at planning time.
Windows-native acceptance therefore needs a Windows runner/desktop. The repository
already has a Windows 2022 release workflow; extend it with native build and tests.
Hosted CI is suitable for compilation/install/lifecycle checks. Representative
interactive Windows hardware is needed for honest GPU/animation and Narrator results.

## 2. Fixture families

| Family | Required cases |
|---|---|
| No save / local | Empty library, recent history, malformed/unsupported file, cancelled picker, read failure |
| Money | Ordinary balances, supported/unsupported BuckMe tiers, exact pending chunks, invalid/stale/conflicting edits |
| Inventory | Both characters, empty/missing types, near/over item limits, added weapon/gear/consumable, refused shape |
| Outfits | Available/full/unknown slots, replacement, story outfits, each curated collection, trunk rows, incompatible pieces |
| Garage | Owned/full/empty locations, loose/phone/impounded cars, replace/move, invalid target, missing record, plate variants |
| Builds | Every curated car/BMX code, military native/alias/armed paths, police/special configuration, guard-blocked wheels |
| Progress | Early/late/completed story, blocked prerequisites, partial checklist, trophy dependencies, raw integers/floats |
| World/maps | Each character, outdoor/interior/floor/invalid coordinates, ground sampling, place layers and filtered results |
| Jobs | Every running/waiting/done/error/cancel stage, choose-account, delayed response, lost connection, restart |
| Platforms | Decrypted, encrypted-local, PS5, Xbox, VIctory/Whiplash forms and refusal/selection scenarios |
| Assets | Real small/large vehicles, skinned garment set, hair lines, missing/slow/rejected/corrupt model, GPU loss |
| Recovery | Exact draft match, stale key/revision, interrupted save, partial batch, crash/relaunch, invalid old draft |

Prefer existing fixture builders in `tests/` over invented “realistic” sample JSON.
Fixtures can be expanded where a genuine behavior is missing, but must remain
synthetic or redistributable public catalogue metadata. Never commit uploaded saves,
account tokens, keys, private backups or personal logs.

## 3. Test layers

### A. Rust state and contract tests

- Typed route/section selection and stable identity across filter/sort/save switching.
- Exact serialization for **23 canonical patch categories**, plus alias compatibility.
- Integer limits, hash parsing, plate encoding, units, boolean/null/missing semantics.
- Draft seeding from saved edits, delta comparison, undo/discard, copy, recovery and
  old-draft migration; no cross-save leakage.
- Experimental toggle off removes/blocks exactly the affected picks, as baseline.
- Cancellation and stale responses cannot replace a new view's selected data.
- Mutation timeout reconciles backend state; no blind duplicate POST.
- Job transitions and partial batch results retain pending edits that were not saved.
- Errors preserve code, detail, field, slot and actionable recovery context.

### B. Native client + real Python integration

Start the real Python service under an isolated user-data root. Native command/state
tests send the same operations as the UI. Export and parse the resulting save with
the existing Python modules. Compare edited values, record identity/CRC, related
inventory rows and unchanged sections. Compare bytes where deterministic; normalize
only explicitly documented timestamps/IDs where needed, never broad parts of a save.

Key complete sequences:

1. Open → change balance → review → undo → change → save → export → reopen.
2. Switch saves with separate drafts → restart → recover exact drafts → save one.
3. Copy supported edits to several saves → partial refusal → retain correct remaining drafts.
4. Select each of 20 cars and 6 BMX builds → place → undo → place → save/export.
5. Add military native/alias/armed builds → inspect model and delivery-listing identity.
6. Add outfits individually and in bulk for both characters → inspect actual saved
   slots and trunk rows; test limited capacity and explicit replacement.
7. Mod/merge/import a vehicle → write → round-trip portable representation; refused
   Marshall swaps remain refused; targeted wheel recovery keeps unrelated parts.
8. Outfit edit/share/import → validate → save → reread exact piece/slot choices.
9. Completion/world/trophies/raw edits → compare affected and unaffected data.
10. Format import/export and encrypted packaging → reopen with the real engine,
    with fixture-provided keys where supported, without contacting real accounts.

### C. Native component/interaction tests

Use the pinned toolkit's testing support for event/state/layout tests and Windows
UI Automation for installed-window behavior. The choice of test adapter is verified
in P1; do not assume a Chromium selector can drive a native Slint control.

Cover keyboard traversal, Space/Enter/Escape, text selection, clipboard, IME,
search, virtual list selection, per-row actions, modal focus trap/restore, drag/drop,
resize, disabled/busy reasons and stable focus after state polling. Assert effects,
not only labels or the presence of a button.

Native test hooks are compile-time/test-build features. Production builds must not
start UI inspection/control servers or accept test-only synthetic actions.

### D. Visual and motion checks

- Deterministic screenshots at rest, intermediate animation time and end state.
- Capture every editor and workflow family, including dense content and error/empty states.
- Compare at 100/125/150/175/200% DPI; enlarged system text; snapped and maximized windows.
- Test English, a long-label translation, Arabic RTL and CJK/IME input.
- Test Full/Reduced/Off motion and a live OS-preference change.
- Rapidly switch tabs, reopen/close dialogs and filter while assets load. Animations
  cancel cleanly and never trigger stale focus/selection or hidden controls.
- Check contrast, target size, clipped labels, overdraw, scroll traps and whether the
  pending bar leaves a useful editor on a 1366 × 768 Windows display.

### E. Native graphics checks

Build a small real-asset golden set from the pinned catalogue, with every used
required glTF extension, texture type and skeleton/assembly feature represented.

- Compare scene graph/part sets and bounding boxes to the existing assembly logic.
- Compare camera, transform, alpha, skinning and color results with tolerance-based images.
- Verify mouse/keyboard camera and selection, garments/wear states, donor meshes,
  hidden body parts, backdrop/quality and map coordinate transforms.
- Device-loss/recreate, resize/DPI, minimize/restore, software/adapter fallback and
  interrupted asset loads must not lose drafts or crash the ordinary editor.
- Native decoding still applies asset size/URI/required-extension validation.
- Stress repeated viewer opening/closing; retained resources must remain bounded.

3D preview parity is a UI result. It cannot establish whether a modded vehicle or
outfit works in the game. Existing evidence labels remain necessary.

### F. Python regression suite

Run the full relevant engine suite after integration changes, with special attention to:

- `test_platforms.py`, `test_platforms_api.py`, Xbox and encrypted-file families.
- `test_draft_switch_153.py`, `test_draft_recovery_153.py`, `test_garage_saved_draft.py`.
- `test_streetbuilds.py`, `test_bmxbuilds.py`, `test_vicecity_vehicles.py`.
- `test_afterhours_looks.py`, `test_modded_looks.py`, outfit/trunk/share/editor families.
- `test_vicecity_reserve.py`, money/stat/completion/world/trophy/teleport families.
- `test_desktop_shell.py`, `test_windows_launcher.py`, updater and lifecycle families.

Some tests inspect the old UI's literal source or CSS selectors. Preserve them for
the reference app during development. At retirement, map each to a native behavioral
replacement; do not simply delete failing UI tests and report a green migration.

## 4. Initial performance budgets

These are targets to validate/tune against the measured baseline, not promises.
Record CPU, GPU, RAM, disk, Windows build, power mode, DPI, release/debug build and
fixture. Use multiple runs and report median/p95, not a single best frame.

| Measure | Initial release target |
|---|---|
| Window appears, packaged cold launch | ≤1.5 s median on a representative SSD system |
| Empty app ready, including Python | ≤3 s median; report engine startup separately |
| Cached section switch | ≤100 ms p95 to usable content |
| Typing / checkbox feedback | ≤50 ms p95; no animation-induced input delay |
| Normal UI animation | Sustain 60 fps target; p95 frame time ≤16.7 ms on baseline hardware |
| Long main-thread stalls | No recurring >50 ms stalls during ordinary editing |
| Large catalogue filter | ≤100 ms p95 after data indexed; debounce only where necessary |
| Idle native UI CPU | Near idle, target <1% of one CPU core over 60 s; measure Python separately |
| Native UI private memory, no 3D | Initial target ≤180 MiB; final budget justified from measured workload |
| Repeated viewport open/close | Memory returns near the established cache budget; no monotonic leak |
| Minimized/hidden window | Stop decorative/3D rendering; preserve necessary job/draft work |
| GPU assets | Bounded explicit texture/mesh cache with low-memory quality fallback |
| Network/API requests | No duplicate concurrent catalogue reads, no overlapping state poll loop |

Do not sacrifice correctness, accessible text rendering or complete 3D assembly to
hit a guessed number. If a budget needs revision, document evidence and the tradeoff.
Rust is not itself a benchmark result. CPU/GPU/engine/network figures remain separate.

Optimization work follows evidence: keyed incremental updates, virtualized large
catalogues, index/filter work off the UI thread, async image/model decoding, cached
layout/metadata, lazy detail queries, bounded caches, on-demand viewport redraw.
Do not repeatedly serialize the whole draft or rebuild the entire UI on each keystroke.

## 5. Windows-specific acceptance

| Area | Required checks |
|---|---|
| OS/runtime | Supported Windows 10/11 x64; no developer Rust/Python/WebView2 requirement |
| Desktop | Normal/maximized/snapped, taskbar, Alt+Tab, Alt+F4, resize, multi-monitor/DPI changes |
| Native input | Mouse/wheel/touchpad, keyboard, clipboard, IME, high contrast/text scaling |
| Accessibility | UI Automation names/roles/values, focus, Narrator traversal and announcements |
| Lifecycle | Single instance/foregrounding; service start/ready/fail; busy/dirty close; crash cleanup |
| Connectivity | System proxy enabled without hijacking local API; offline assets; backend disconnected |
| Files | Spaces/non-ASCII paths, cancelled picker, read-only destination, full disk, interrupted export |
| GPU | Integrated/discrete adapters, RDP where supported, device loss, missing capabilities |
| Xbox | Broker presence, x64/ARM64 refusal rules, Xbox app open/sign-in state, diagnostics; no unauthorised cloud writes |
| Updates | Version pair, install over current release, rollback/failure, no lost drafts/settings/backups |
| Uninstall | Remove program only; retain user saves/backups/settings as current installer does |

Ordinary UI tests may run under the software renderer. Those do not substitute for
GPU acceptance. Hosted CI also does not prove PS5 network discovery or physical Xbox
delivery. Explicitly record physical-console checks as unperformed until actually run.

## 6. Build and release pipeline

1. Pin Rust/toolkit/dependency versions; commit `Cargo.lock`; document licences and sources.
2. Build the native executable in release mode for `x86_64-pc-windows-msvc`.
3. Build the Python engine as a separately named service executable with its existing
   workers, cryptography, console/Xbox helpers and required assets.
4. Keep the main shortcut/executable identity `ViceCitySaves.exe`; place the service
   under an internal path so invoking it cannot recursively start the native shell.
5. Remove pywebview/WebView2 dependencies from the new package only after no native
   feature relies on them. Keep a manifest of all bundled assets/data licences.
6. Update Inno Setup packaging, mutex/lifecycle handling and upgrade paths. Keep
   installation per-user and data separate from program files.
7. Run native integration, engine regression, installed-app smoke, upgrade and
   uninstall tests on Windows. Record executable/installer hashes and logs.
8. Produce a reviewable release candidate artifact. Publish/update download links
   only for the verified version pair; do not point the site at an unfinished build.

Code signing depends on an actual available signing identity. Do not claim an
Authenticode signature or silently invent a publisher certificate. An unsigned build
retains accurate installer/release information, as the current release does.

## 7. Release report template

```text
Native UI commit / Python engine commit:
Rust / Slint / wgpu / Python versions:
Windows build / CPU / GPU / RAM / scale:
Installer hash:

Feature ledger: verified / total; unresolved rows:
Contract tests: passed / failed / skipped, reasons:
Python regression tests: baseline vs current:
Native interaction and accessibility results:
Real-asset renderer results:
Revision A / B / C evidence links:
Performance baseline vs native, median and p95:
Fresh install / upgrade / rollback / uninstall:
Physical PS5/Xbox checks actually performed:
Known limitations and release blockers:
```

No “all features preserved,” “fully native,” “faster,” or “Windows tested” release
claim without the matching evidence. A running Home screen and green compile are
useful milestones, not completion of this plan.
