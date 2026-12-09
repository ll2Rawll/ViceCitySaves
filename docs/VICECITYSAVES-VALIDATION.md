# ViceCitySaves validation — 9 December 2026

## 0.4.0 Military and wheel donors

Added **Garage → Military** for the eight catalogued military builds and **Merge Cars → Wheels & tyres**, with a Marshall shortcut and a cached wheel-part catalogue. The existing engine writers and restrictions remain intact. See [the vehicle research report](VICECITYSAVES-VEHICLE-RESEARCH.md) for primary sources, exact Marshall part metadata and instructions.

- Focused regression suite: **96 passed, 23 skipped** across the new vehicle tests, aircraft calls, armed builds, Xbox report wording, call-platform notes, Merge Cars, checked part swaps, forced mods, fork protection and BuckMe reserve tests. Skips require unavailable real saves, game files or hardware-dependent fixtures.
- Actual browser import/save/reload/export: **passed**, using a synthetic garage save and the real hosted 3D manifest. The exported file contains an armed APC with a road-car delivery listing and a Banshee whose original rim/tyre words were replaced by Marshall `08eee0a0` / `d651eac4`. The imported source file is unchanged. Both new panels fit 1440, 1024, 768, 600, 390 and 320 px. Save was exercised at phone width with reduced motion. No uncaught JavaScript errors.
- The real 3D viewer rendered the transplanted wheels. A separate page with the asset catalogue disabled verified the unavailable-data explanation. Screenshots are `screenshots/military-garage-{1440,390}.png` and `screenshots/wheel-workbench-{1440,390}.png` (ignored, not bundled into source).
- Visual review corrected selected-vehicle warnings widening the phone layout and the inherited 3D editor's minimum width. Camera buttons wrap at narrow widths. Component screenshots temporarily hide floating app chrome and disable sticky positioning in the captured workbench.
- JavaScript syntax, Python compilation and whitespace checks passed. Source metadata is version 0.4.0. The new explanatory text is English; existing translations remain available.

The test validates the saved part records and editor preview, **not console gameplay, suspension height, wheel clearance, handling, or delivery on every game build**. The synthetic fixture has garage/compendium sections and a minimal valid money section; its deliberately absent character progression is not evidence of complete real-save coverage. The newer expcodes HQ fitment/handling studio was researched but not imported.

Reproduce with an empty local service on port 3001 and Chromium installed:

```sh
.venv/bin/python tools/check_vicecity_vehicles.py
.venv/bin/pytest -q tests/test_vicecity_vehicles.py tests/test_garage_aircraft_call.py tests/test_garage_armed.py tests/test_garage_armedxbox_195.py tests/test_garage_call_ps5only.py tests/test_garage_mergecars_156.py tests/test_partswap_155.py tests/test_garage_mods_force_156.py tests/test_vicecity_fork.py tests/test_vicecity_reserve.py
```

## 0.3.0 BuckMe reserve

The new Money control sets a combined checking/pending total up to $50m, with at most $2m in checking and exact $1m pending payments. See [the research report](VICECITYSAVES-BUCKME-RESEARCH.md) for sources, validation and limits. The actual import/save/export check is `tools/check_vicecity_reserve.py`; its exported synthetic save reads back as $2m checking + 48 payments of $1m. The focused regression suite passed **106 tests**. The real reserve workflow and the existing six-width home/interface checks passed with no JavaScript exceptions. Syntax and whitespace checks passed. This is not a physical-console test. Earlier design validation below remains historical.

## Source provenance

Original repository: https://github.com/NotHGM/save-garage

Pinned commit: `1ce831edcaaba47e45a57733a44b97c83ffeb064` (engine 1.56.0).

This fork retains the Git history, original source, licenses, credits and feature implementations. It modifies the shell, welcome flow, shared styling, desktop data-folder identity and upstream update eligibility. Its public repository is [ll2Rawll/ViceCitySaves](https://github.com/ll2Rawll/ViceCitySaves); v0.4.0 is distributed as a source release with checksums. It has not been packaged as a signed desktop installer. The release README and screenshots document the shipped interface and its validation limits.

## Current redesign checks

- Affected regression tests (`test_calm_page_152`, `test_vicecity_fork`, `test_api_guards`, `test_money_cash`): **22 passed**.
- Updated browser checks: **passed** at 1440, 1024, 768, 600, 390 and 320 px. Verified no horizontal overflow, no overlapping header controls, home-dock geometry, dark appearance for returning light-theme users, all seven feature dialogs, progressive console setup, capability expansion, search, Help/Credits, real file picker and reduced motion. No uncaught JavaScript exceptions.
- Repeated the real engine round trip through the redesigned interface, including saving from the 390 px phone layout: **passed**. The exported bytes have cash 750 and bank 15000; the imported source file remains unchanged.
- JavaScript syntax, Python compilation and whitespace checks: passed.

## Earlier engine baseline

- Full original suite: **3,017 passed, 308 skipped, 42,445 subtests passed**, with seven initial failures.
- All seven failures were corrected: a missing quote on the capabilities disclosure; the preserved Connect step indicator; and original documentation/credit passages restored to the main README. **All seven passed on the targeted rerun.** No original tests were weakened or deleted.
- Final focused checks (fork updater protection, original calm-page checks, API guards and Windows updater tests): **21 passed, 3 skipped**. This includes a new test proving an exported source directory without `.git` cannot install upstream binaries over the fork.
- JavaScript syntax checks, Python compilation and `git diff --check`: passed.

The original suite was run once in full during the initial fork, then affected failures and relevant checks were rerun after corrections. The full suite was not repeated for this interface redesign; current checks are listed separately above. Skipped tests depend on unavailable real saves, keys, platforms, hardware, or optional upstream test tooling; they are not represented as passing.

## Real engine round trip

Used `tests/test_platforms.py::money_jsav`, an existing synthetic test fixture, with no private player data:

1. Import the generated `SARC0001` through the actual file picker.
2. Open the real Money editor.
3. Change Lucia's cash from **$500 to $750**.
4. Use the actual pending-edit save button.
5. Export the resulting file through the app.
6. Parse the downloaded bytes with the original `money.scan` implementation.
7. Confirm cash is **750** and bank remains **15000**, then close the file.

Result: **passed**. An intentionally incomplete earlier fixture was rejected by the original validation rather than opened as a valid save. The valid minimal money fixture lacks the complete character/skill sections, so it is not evidence for full wardrobe, garage, map or character editing. Those implementations remain covered to the extent of the upstream automated suite.

Synthetic data was removed from the project runtime folder after testing. Production UI ships without demo saves or fabricated balances.

## Visual review

Inspected the new dark desktop, phone, editor and pending-edit screens. Corrected inherited mobile Help positioning and a narrow-screen background overflow. Replaced the home transfer stepper with a four-action dock while retaining the state-aware transfer route inside workflows. Checked readable bank and character cards. Screenshots are in the ignored `screenshots/` folder.

The new introductory copy is English; existing localized editor strings and language selection are retained. Unusual deep editor states still need representative real-save visual review before a production binary release.

## Cloud design preview

The preview is explicitly read-only. `scripts/preview.py` serves the actual app from a separate loopback engine and permits only static assets, empty state and platform-status reads. It refuses all writes, other API reads and active/signed-in sessions. It does not alter the engine's Host/Origin or local-file protections. Open save explains how to run locally in preview mode; personal file inputs remain omitted and console actions are disabled. Original static translation dictionaries are available through the preview.

Checked: rendered preview, banner, disabled console discovery, absence of local file actions, POST rejection, private API-read rejection and download rejection. Full capability is available by running the source locally; the preview is for reviewing the design.

## Reproduce

```sh
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -q --disable-warnings
.venv/bin/python engine/main.py --port 3001 --no-browser
```

In another terminal, with an empty local session:

```sh
.venv/bin/python tools/check_vicecity_ui.py --url http://localhost:3001
.venv/bin/python tools/check_vicecity_roundtrip.py --url http://localhost:3001
```

The browser checker uses installed Chromium; install a compatible Chromium executable if unavailable. To serve a read-only preview of the empty service on port 3000:

```sh
.venv/bin/python scripts/preview.py --backend-port 3001 --port 3000
```

## Not verified here

Physical PS5 pairing/download/send-back/game loading, Windows Xbox account/cloud sync, actual game integrity after experimental edits, network-hosted 3D asset availability, and signed Windows/macOS/Linux distribution. These need the player's hardware, credentials and representative saves. The fork preserves all upstream experimental warnings and does not upgrade any feature's tested status.
