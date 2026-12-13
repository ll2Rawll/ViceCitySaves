# Save Garage 1.60.1 in ViceCitySaves v0.9.0

ViceCitySaves v0.9.0 moves from Save Garage [1.57.0](https://github.com/NotHGM/save-garage/commit/381f458fe8096cbaddc3eef4947fb0f0f3eeedd1) to [1.60.1](https://github.com/NotHGM/save-garage/commit/4232e85db6fc4a2ecd35e8611f61f68902dd7c8b). The [upstream comparison](https://github.com/NotHGM/save-garage/compare/v1.57.0...v1.60.1) covers 475 files, including 127 under the engine and interface directories. [VICECITYSAVES.json](../VICECITYSAVES.json) records both versions and pins the upstream commit.

[Release notes](releases/v0.9.0.md) · [Windows upgrade](WINDOWS-INSTALLER.md) · [Source installation](../README.md#install-and-run) · [Original contributors and licenses](../CREDITS.md)

## What changed since 1.57.0

Each version links to the full notes from Save Garage. The service availability and signing details for official Save Garage builds apply to those builds only.

| Upstream release | Changes included in this update |
| --- | --- |
| [1.58.0](https://github.com/NotHGM/save-garage/releases/tag/v1.58.0) | Restore selected Xbox slots from older downloads or backups. Repair duplicate vehicle records, find trunks in the Studio, edit individual stunts and challenges, name saves and explore 1,271 more NPC looks. |
| [1.59.0](https://github.com/NotHGM/save-garage/releases/tag/v1.59.0) | A dedicated NPC swap section, exact consumable counts, parts for personal vehicles, local 3D model imports and GarlicSaves queue positions. |
| [1.59.1](https://github.com/NotHGM/save-garage/releases/tag/v1.59.1) | Traditional Chinese, experimental body sliders and shareable body codes for Jason and Lucia. Fixes cases where completed GarlicSaves jobs appeared to fail. |
| [1.59.2](https://github.com/NotHGM/save-garage/releases/tag/v1.59.2) | Accessible colour choices, clearer vehicle delivery warnings and fixes for Lucia’s hair and the GarlicSaves Priority queue. |
| [1.59.3](https://github.com/NotHGM/save-garage/releases/tag/v1.59.3) | Reports a GarlicSaves service problem when a request returns an HTML error page with HTTP 403. |
| [1.59.4](https://github.com/NotHGM/save-garage/releases/tag/v1.59.4) | Reduces false offline messages and restores retries when GarlicSaves is reachable. |
| [1.59.5](https://github.com/NotHGM/save-garage/releases/tag/v1.59.5) | Sends large saves in chunks, checks the service’s own health, improves Priority handling on slow connections and adds taillight tints. |
| [1.60.0](https://github.com/NotHGM/save-garage/releases/tag/v1.60.0) | HD car previews, build presets for multiple cars, experimental 16-slot trunks, saved outfit editing, NPC wardrobe support, Light and System themes, text scaling, CSV and JSON progress exports, Xbox app detection and earlier PS5 key checks. |
| [1.60.1](https://github.com/NotHGM/save-garage/releases/tag/v1.60.1) | Direct local-file entry on Windows, optional omission of manual saves on PS5, recovery from damaged settings at sign-in, better diagnostics and tattoo removal feedback. GarlicSaves downloads can continue while data is arriving. |

## How the changes fit the fork

**Xbox.** Keep the game closed during a send. The [Story setups](RETAIL-XBOX-STORY-SETUPS.md) action prepares a local copy in a spare manual slot. Review all pending slots before sending. The **Send to Xbox** button still appears alongside saved edits. **Restore an older save** selects specific slots from an earlier download or a pre-send backup. It can replace current cloud progress in those slots. Check the dates and slot names before confirming.

[Cloud handoff recovery](XBOX-DELIVERY-AUDIT.md) is for an interrupted or uncertain send. Use **Finish cloud handoff** when offered or **Check cloud copy** to compare a previous send with current cloud data. A verified receipt records what the service returned. Only the console can confirm which slot the game actually loaded after syncing.

**PS5.** **Remove this save** keeps the manual save on the PC but leaves it out of the next transfer. The next send replaces the console set, so the omitted save disappears from the console. Review omissions and choose **Put it back** before sending to undo the selection. Autosave and the last story save are protected. GarlicSaves access depends on the service. The fork ships without the official backup relay token.

**Garage.** The compact Mod shop, [20 Night Collection cars](STREET-BUILDS-AUDIT.md), [six BMX builds](BMX-BUILDS.md), [Military page](VICECITYSAVES-VEHICLE-RESEARCH.md#military-vehicles), [wheel recovery](WHEEL-RECOVERY.md), [bulk fuel refill](VEHICLE-FUEL.md) and [purple underglow](VEHICLE-UNDERGLOW.md) remain alongside the new Studio tools. Locally imported 3D models take priority over hosted HD models. Standard models provide a fallback where available. No game-model download is required to install the editor.

Build presets are stored on the computer. With Experimental enabled, select **Save as build preset**, choose the target cars and preview what fits before saving. A preview cannot establish how an experimental part or oversized trunk will behave in the game.

**Characters and progress.** The classic Wardrobe remains the default. **Try the new Wardrobe (preview)** opens the alternate editor. The [After Hours collection](AFTER-HOURS-OUTFITS.md) still offers 20 outfits for each character. The [BuckMe reserve planner](VICECITYSAVES-BUCKME-RESEARCH.md) and custom saved ammo counts remain available. **Completion → More you can do → Export progress** produces a read-only CSV or JSON report.

**Windows.** The installer retains the ViceCitySaves data directory, WebView2 host and separate updater identity. Close the running app and install v0.9.0 directly. Source installations still use their own data folders. Keep a backup before changing an installation or a save.

## Reproduce the checks

From a development checkout with the test dependencies installed, run the following. The browser check also needs Playwright and Chromium.

```sh
python scripts/audit_upstream_engine.py
python -m pytest -q tests/test_upstream_audit.py tests/test_xbox*.py tests/test_download_site_publish.py
python scripts/check_download_site.py
```

The [runtime inventory](../packaging/upstream/save-garage-1.60.1.json) pins 813 upstream files. The audit compares content hashes and checks [reviewed differences](../packaging/upstream/reviewed-changes.json) for an explanation and matching hash. For modified Python files it also checks that upstream classes, methods and functions remain present. The [Windows build](WINDOWS-INSTALLER.md#build-on-windows) checks the packaged engine and resources separately.

File coverage alone cannot verify behaviour. The Xbox tests use simulated storage, and the download-site browser check uses a local server. A live transfer, first launch of the installed Windows app and actual in-game results each require separate verification. Keep original saves and avoid sharing personal save data in bug reports.
