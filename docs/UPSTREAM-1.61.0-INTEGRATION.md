# Save Garage 1.61.0 in ViceCitySaves 1.2.3

[Upstream comparison](https://github.com/NotHGM/save-garage/compare/v1.60.1...v1.61.0) · [Pinned engine](https://github.com/NotHGM/save-garage/commit/bed8c3cf53f43b9955e6d86010736a033fb7604d) · [Release notes](releases/v1.2.3.md) · [Earlier integration](UPSTREAM-1.60.1-INTEGRATION.md)

The integration uses the tagged source, including the engine, interface, translation catalogues, transfer workers, tests and credits. The [inventory](../packaging/upstream/save-garage-1.61.0.json) covers 821 files in engine, ui and vendor plus the requirements file, counted together. Of those, 787 match upstream exactly and 34 have [reviewed fork differences](../packaging/upstream/reviewed-changes.json). The audit checks that modified Python modules retain the upstream definitions. The Windows package check also inspects the installed resources and compiled Python modules.

## Using the update

- Open **More tools → Missions** in Edit to inspect chapter and mission progress. Descriptions for unplayed missions start hidden. The tab works without remote artwork. Mission images and some descriptions come from GTABase.com, as credited in the app.
- On Windows and Linux, **VODKA on this PC** offers local save detection or folder selection. This destination is experimental. Close the game and back up the original before writing.
- The Garage combines the new vehicle protection choices with the fork’s lighting, custom builds and fuel controls. The standard and high-quality editors use the same undo history. The fork retains its wheel compatibility checks.
- PS5 transfers stop if the console requests settings. Select **User data** only. If a transfer stops after sending files, inspect the destination before retrying. Existing downloads can retry decryption without another console download. The standard PS5 route uses GarlicSaves, which receives the save and account ID. The official Save Garage fallback service token is absent from this fork.
- Xbox retains the saved-edits action, selected-slot recovery, transfer receipts and cloud handoff checks. A verified upload cannot establish which save the game loaded on the console.

## Verification

Run these commands from the project root with the development dependencies installed.

```sh
python scripts/audit_upstream_engine.py
python scripts/audit_ui_controls.py
python -m pytest -q tests/test_upstream_audit.py tests/test_fork_upgrade_1601.py tests/test_fork_garage_1601.py tests/test_vehicle_protection.py tests/test_missions_162.py tests/test_vodka_161.py tests/test_consettings_161.py tests/test_keepawake_161.py
python scripts/check_download_site.py
```

The synthetic Xbox regression reads one completed mission, adds a vehicle with underglow and protection, refills it, exports and reopens the slot, verifies the checksum and progress, then removes both options. The browser test in tools/check_coast_interactions.py holds the file picker open during VODKA detection and checks the selected save on both the console chooser and PS5 screen. The Windows smoke test loads the installed editor and checks that chapter navigation leaves the draft clean. Hardware transfers and gameplay are outside these checks.
