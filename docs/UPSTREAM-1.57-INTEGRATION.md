# Save Garage 1.57.0 integration

ViceCitySaves v0.8.0 merges upstream tag `v1.57.0`, commit `381f458fe8096cbaddc3eef4947fb0f0f3eeedd1`, from the previous common base `1ce831edcaaba47e45a57733a44b97c83ffeb064`. This is an engine and interface update, not a version-label change.

## Additions retained

| ViceCitySaves addition | Integration |
|---|---|
| Windows desktop package | Fork launcher, WebView2 shell, data directory, updater isolation, installer validation and release pipeline retained. |
| After Hours interface | Theme, compact navigation and save bar retained. New per-save undo and send-back status remain available. |
| BuckMe reserve | Existing writer, planner and review remain. |
| 20 custom cars and six BMX builds | Curated catalogue, previews, import destination, review and undo retained; old codes still decode under the new sharing format. |
| Military and armed builds | Dedicated Military tab, delivery aliases and armaments retained. |
| Wheel safeguards | Unsafe Marshall transplants remain rejected by the engine across garage writers; existing affected vehicles can still be repaired. |
| Purple underglow | Existing/add vehicle choices retained; Studio Lights adds the same control with snapshot undo/redo. |
| Fill all gas tanks | Existing bulk writer retained alongside upstream's separate Condition tools. The bulk refill runs after additions. |
| 40 After Hours outfits | Twenty choices per character retained. Orange Protocol rebuilt with supported pieces because the old orange mascot body fails upstream's new visibility check. Its actual model preview is regenerated. Saved outfit and trunk-assignment limits remain documented. |
| Custom saved ammo | Explicit 1–9,999 counts retained for both characters, including 1.57 non-lethal types, with ordinary refill behavior and the runtime-clamp explanation. |

## Mod shop coverage

The compact Studio retains all ten categories: Car, Presets, Paint, Wheels, Body, Lights, Interior, Plate, Merge and More. Own-model slots, additional options, wheel filtering, Force, factory restore, source-part fitment, paint finishes, plate designs/text, custom preset sharing, handling, condition and the full Merge Workbench remain wired to their existing engine operations.

The car picker uses a compact strip with searchable vehicle names and garage locations. The preview and controls share the workspace without the main application's sidebars. Camera, turntable, light-bar and parts-only controls remain; quality, backdrop and configuration selectors are under View settings. Narrow layouts keep every category and Done reachable. Undo/redo includes our extra lighting edits.

## Validation and boundaries

- `tests/test_custom_ammo.py`: saved quantity boundaries, invalid/stale input, copy remapping, combined inventory edits and non-lethal counts.
- Existing vehicle, underglow, fuel, build, outfit and Windows tests protect the fork additions.
- Upstream 1.57 tests exercise its new writers and save-transfer behavior.
- `tools/check_modshop.py`: live app, real cached model assets, all sections, custom part/lighting edits, undo/redo, seven screen sizes, save/reload/export, fuel and original-file preservation.
- `tools/check_afterhours.py`: both 20-look collections, individual/bulk staging and undo through the actual interface.
- `tools/check_street_builds.py`: 20 cars and six BMX builds, selection/import/undo, six widths and save/reload/export.
- `tools/check_custom_ammo.py`: keyboard and numeric validation, normal refill, five widths, save/reload/export/reopen and returning to normal full load.
- `scripts/check_windows_package.py`: installed binary's upstream version, compact UI assets and real HTTP save roundtrips, followed by native Windows desktop checks.

These are software and save-format checks, not physical-console tests. The upstream ammo clamp remains a gameplay limitation. 3D models use upstream's access policy; official-release credentials are never added to this fork. Private saves and research files are excluded from the release.
