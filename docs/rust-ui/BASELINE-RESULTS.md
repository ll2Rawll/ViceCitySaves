# Planning baseline results — 11 December 2026

Source baseline: `d847c4a6a6897926e743da660c0d158d6bc00a12`.
Environment: the selected Linux Cloud workspace. No native Rust application has
been built or tested in this phase. No physical-console operations were performed.

## Selected existing regression checks

```sh
.venv/bin/python -m pytest \
  tests/test_streetbuilds.py \
  tests/test_bmxbuilds.py \
  tests/test_afterhours_looks.py \
  tests/test_modded_looks.py \
  tests/test_vicecity_vehicles.py \
  tests/test_vicecity_reserve.py \
  tests/test_desktop_shell.py \
  tests/test_windows_launcher.py \
  tests/test_draft_switch_153.py \
  tests/test_draft_recovery_153.py \
  tests/test_platforms.py -q
```

Result: **180 passed, 2 skipped, 1,919 subtests passed**, 21.66 seconds.

The two skips are the actual Windows Job Object child-process test and the optional
real-platform-save test requiring externally supplied keys and test data. Their
skip conditions are in `tests/test_desktop_shell.py` and `tests/test_platforms.py`.
The tests are retained. No assertion was changed to achieve this result.

This is a selected baseline, not a claim that all 273 test modules were executed.
It covers the collections, vehicle protections, reserve planner, existing launcher,
draft behavior and synthetic platform serialization important to this migration.

## Planning checks

- All 23 recorded UI-root source files match their baseline SHA-256 fingerprints.
- The feature ledger has **102 unique capability IDs**. All remain planned.
- The backend patch inventory contains **24 keys / 23 canonical categories**;
  `changes` is an alias for `money`.
- Local links among the plan documents resolve.
- The audit reads repository source without importing the engine or accessing saves.

## Not yet measured or verified

Native startup, CPU/GPU/memory/frame performance, native accessibility, real-asset
Rust rendering, Windows installation, native draft compatibility, and native feature
parity. Those are implementation/release gates in [VERIFICATION.md](VERIFICATION.md).
The proposed budgets there are targets, not measured results.

## Scope of changes in this phase

Planning documents, a source inventory and its reproducible audit tool only.
No changes to the app UI, Python save engine, vehicle/outfit presets or installer.
The cancelled underglow investigation is not included.
