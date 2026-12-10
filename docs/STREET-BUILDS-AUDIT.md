# Project audit and the Night Collection

Audit date: 10 December 2026. Repository: `ll2Rawll/ViceCitySaves`.
Implementation branch: `feature/curated-street-builds`, based on the complete layout redesign at `a55bf080` (main at `e60ba868`).

## Outcome and scope

The project can support a curated collection of complete, garage-ready builds through its existing portable vehicle format. The new **Garage → Custom builds** collection contains 20 distinct models: all nine models classified as Supercars in this checkout, plus eleven Sports models. It has filters, individual build sheets, geometry previews, destination selection, explicit replacement, pending changes and undo. Saving and exporting continue through the existing engine.

This review covered repository architecture, the editing and export boundaries, platform adapters, vehicle catalogues and record construction, sharing validation, wheel recovery, the 3D pipeline, interface workflows, packaging and regression coverage. The vehicle path received the deepest code and data inspection. Existing tests provide broader regression coverage across the other features. This is not a line-by-line security certification, a new audit of every external service, or a physical-console gameplay test.

No player saves, account identifiers, authentication tokens or console data are embedded in the collection. Portable codes were generated from synthetic test containers through the real garage writer. The presets store model/part hashes and bought-part rows, not a copied player's save.

## Findings that determine what these builds do

| Finding | Evidence | Decision |
|---|---|---|
| No verified persistent vehicle-invincibility field is available in the garage writer | `garage.py` accepted requests, record words/rows, upgrade and mod mappings; existing protection research | No invented invincibility, proof-bit, health-overflow or damage-multiplier write. “Indestructible” is not promised. |
| Upgrade stages are known; absolute fastest configurations are not | `garagemods.py` model-specific engine families, transmission and boost slots; `garage.UPGRADES` | Use stage 4 where that engine family is mapped, transmission level 3, turbo and nitrous on combustion builds. Retain original engines where unmapped. Neon uses KERS and no added combustion turbo/nitrous/exhaust. |
| The stock dump has handling identifiers and health, not measured performance | Pinned `vehicles.json`, fields `HandlingId`, `DefaultBodyHealth`, `WheelScale`, `WheelScaleRear` | Show stock references as references. Do not publish fabricated mph, acceleration, grip or durability gains. |
| All 20 selected models have stock body health 1000 in that dump | Same pinned metadata, matched by model name/hash | Do not confuse 1000 health with immunity. No health values are edited. |
| Cross-model wheels have caused a reported delivery crash | [Wheel recovery report](WHEEL-RECOVERY.md), `vehiclewheels.py`, final garage guards | Choose rims with geometry in each receiving model's own manifest entry. Keep native tyre and size words. Preserve the existing blocked-part policy. |
| A 3D preview is not a physics simulation | `garage3d.js` assembly, `viewer3d.js` mesh fitting and paint display | Use the renderer to inspect proportion and visible fit only. No suspension, collision, aero or speed claims follow from the image. |
| The selected named liveries have no renderable texture/mesh entries in the current asset manifest | All 13 selected livery hashes are absent from their model's `mods`/`decals` geometry; reproducible model inspection | Save the real catalogue livery words, but label previews **Geometry study · livery not shown**. Do not fabricate livery artwork. |
| Per-part finishes are real save options but are not fully rendered | `garagemods.NOT_3D`, record-backed respray slots, current renderer | Store carbon/metal/caliper choices in the build sheet. Preview text explains missing finish textures and approximate factory paint. |
| Whole-body arbitrary color is not established by this writer | Existing Mod shop paint is a preview operation | Preserve the donor/configuration's saved color parts; no arbitrary RGB save patch or promised custom body color. |
| A share operation's existing `tested` flag describes the import mechanism | `vehicleshare.TESTED` and the garage shared-add log | New collection API reports `tested: false`; the UI explicitly says complete builds await console testing. Prior transport testing does not certify these designs. |

The invincibility finding is an evidence limit, not a proof that every possible save-triggered mechanism is impossible. The [existing protection investigation](VICECITYSAVES-GODMODE-RESEARCH.md) documents runtime natives such as `SET_ENTITY_INVINCIBLE` and `SET_ENTITY_PROOFS`. A runtime function/address is not a known serialized vehicle field. The missing evidence is a repeatable save → cold load → protection result on the target game build.

The [vehicle-value follow-up](VEHICLE-VALUES-RESEARCH.md) found six candidate protection booleans in a separate published `CSaveGarages` schema and numeric damage multipliers in handling metadata. Neither is mapped to the current inventory-backed garage records. It includes a read-only JSAV checker to look for the candidate fields without inserting or changing them.

## Architecture and feature audit

| Area | Inspection and existing protections | Result / remaining limits |
|---|---|---|
| Application/API | `engine/app.py`: session state, request routing, job locks, source snapshots, local/export paths, Host/Origin/network restrictions, optional desktop token | New catalogue endpoint is read-only and remains behind the normal request guard. No additional write API or service exposure was introduced. |
| Save containers and common editing | `money.py`, `savedit.py`, `featurelib.py`: expected-value edits, bounded types, section reconstruction and read-back checks | Reused unchanged. The new tests compare non-vehicle sections with an ordinary add of the same model, including expected ownership/compendium updates. |
| Garage identity and placement | `garage.py`: native model/spec/item, garage ownership and capacity, record CRCs, unique keys, tracking cleanup, replacement restrictions | Complete imported records use the model's native identity; no delivery alias is used. An occupied spot requires explicit replacement. |
| Vehicle parts and performance | `garagedata.py`, `garagestock.py`, `garagemods.py`, `_mods_for_build`, `_mod_changes`, `_check_mods` | Explicit own-model choices; no “last option is fastest” heuristic. Unknown engine families are retained. Generated source tables are not hand-edited. |
| Portable builds | `vehicleshare.py`: size/count bounds, CRC, allowed car/row shape, catalogue ownership, foreign-row checks, tracker stripping, trial apply and exact read-back | The collection uses this path. Damaged codes and unsupported wheel words are rejected in new tests. Duplicate retry is idempotent. |
| Wheel recovery and Merge Cars | `vehiclewheels.py`, final garage checks, [recovery documentation](WHEEL-RECOVERY.md) | Existing repair and blocked foreign-wheel controls remain. No lifting, oversizing, monster-tyre transplant or claimed bulletproof tyre option was added. |
| 3D assets | `models3d.py`, `garage3d.js`, `viewer3d.js`; published manifest and 339 referenced GLB files (~30 MiB) | All 20 assemblies rendered using the existing Showroom. Every selected rim, splitter, skirt, wing, diffuser and hood has own-model geometry. Texture limitations are visible to users. |
| Other editor pages | Money/reserve, guns/ammo, consumables, wardrobe, stats, completion, world, teleport, raw stats, save data, trophies and repairs; existing regression suite and previous layout checks | No feature was removed. Broad automated regression results are recorded below; no new claims about in-game behavior of these existing features. |
| PS5 transfer | Existing session/backup/allocation and signed-copy paths, related tests | Not exercised against a physical PS5. New vehicle presets only affect the shared garage-edit payload. |
| Xbox and platform exports | `platforms.py`, `xboxsave.py`, `xbox_cloud/uploads.py`: new-file export, archive/path checks, backup and target hashes, upload-plan validation, account/game consistency checks | Synthetic export tested. No live account, cloud upload or console save was modified. |
| Browser layout and accessibility | Shared navigation, named buttons, keyboard-focusable filters, native disclosure controls, status/error messaging, six widths | Collection can be browsed before Experimental is enabled. Existing target selector and keyboard-accessible save/undo flow reused. Geometry failure does not remove the build sheets or placement route. |
| Distribution | Windows PyInstaller spec includes engine modules and UI tree; release workflow; Linux/macOS scripts | New module/images are included by existing packaging rules. New build tests added to Windows regression command. No installer or release was published in this audit. |
| Updater and previews | `updater.detect` checks the ViceCitySaves fork marker; `scripts/preview.py` denies writes and active personal sessions | Upstream updater remains disabled for the fork. The public visual preview is not a save-editing service. |
| Provenance/dependencies | Existing GPL/NOTICE/credits retained; public asset and metadata revisions recorded; `pip check` | Installed dependencies are consistent. No claim of a comprehensive CVE scan or a legal review of third-party game assets. |

## The 20 designs

These are model-led compositions using existing game parts, not newly fabricated meshes or textures. Builds without a named livery selection retain their factory livery parts. Each exact hash and descriptive label is in the UI build sheet and `engine/streetbuilddata.py`; the human-authored choices are in `tools/streetbuilds/plans.py`.

| Model | Build | Visual direction | Performance |
|---|---|---|---|
| '95 Cheetah | Acid Cathedral | Acid Trip; inset classic fives; period race wing and retro aero; pink hardware/carbon | Stage 4 / transmission 3 / turbo / nitrous |
| Emerus | Prism Shift | Felipe Pantone; Dinka SPL wheels; competition nose and matched diffuser; integrated rear form | Stage 4 / transmission 3 / turbo / nitrous |
| Furia | Grid Reaper | BINJA race graphics; race sport wheels; finned skirts and track wing; red hardware | Stage 4 / transmission 3 / turbo / nitrous |
| '96 Infernus | Afterburner 96 | Bolted telephone wheels; retro race wing; adjustable diffuser; orange metal/carbon | Original engine / transmission 3 / turbo / nitrous |
| Itali RSX | Wasteland Royalty | Wasteland Survivor; deep dishes; bunny spoiler and aggressive sills; violet accents | Stage 4 / transmission 3 / turbo / nitrous |
| Tempesta | Eaton Afterhours | Tristan Eaton mural; domed turbofans; high wing and winglets; pink hardware | Stage 4 / transmission 3 / turbo / nitrous |
| Thrax | Obsidian Crown | Deep multispokes; curved splitter; gold hardware and dry carbon; own rear aero retained | Stage 4 / transmission 3 / turbo / nitrous |
| Vitello | Civil Disobedience | Cleon Peterson; short open fives; track wing and competition aero; red hardware | Stage 4 / transmission 3 / turbo / nitrous |
| Zorrusso | Ultraviolet Blade | Aero sport wheels; low flat wing; finned splitter/skirts; open cockpit and purple accents | Original engine / transmission 3 / turbo / nitrous |
| Banshee | Hotline 99 | JS Retro Racer; Sensei turbofans; GT wing and square winged skirts | Stage 4 / transmission 3 / turbo / nitrous |
| Carbonizzare | Typoe Vice | Typoe; fractal wheels; curved aero and competition wing; pink accents | Stage 4 / transmission 3 / turbo / nitrous |
| Comet S2 | Dimension Runner | Another Dimension; deep multispokes; top mounted race wing and angular diffuser | Stage 4 / transmission 3 / turbo / nitrous |
| '88 Comet | Marble Riot | PichiAvo; rounded fives; large ducktail and adjustable diffuser; gold details | Stage 4 / transmission 3 / turbo / nitrous |
| Coquette | Venom Circuit | Open Casket sport wheels; race nose/diffuser; top mounted wing; green hardware | Original engine / transmission 3 / turbo / nitrous |
| Coquette D10 | Dazzle Protocol | Dazzle Glitch; split-spoke wheels; race hood and aero; blue hardware | Stage 4 / transmission 3 / turbo / nitrous |
| Growler | City Limit | Citylets; large turbofans; compact finned skirts and race wing; orange details | Stage 4 / transmission 3 / turbo / nitrous |
| Neon | Ion Ghost | Forged pincer wheels; large ducktail; clean four-door outline; blue metal/carbon | Original engine / transmission 3 / KERS |
| Schafter V12 | Executive Riot | Flat classic sixes; low lipped wing; race skirts; violet hardware | Stage 4 / transmission 3 / turbo / nitrous |
| '85 Sentinel | Cassette Club | Deep-dish snowflakes; two-tier skirts; adjustable wing and raised hood; orange hardware | Stage 4 / transmission 3 / turbo / nitrous |
| Sultan | Storm Chaser | Neon Storm; turbofans; tall flat wing and adjustable diffuser; pink hardware | Stage 4 / transmission 3 / turbo / nitrous |

“Stage 4” and “level 3” mean the highest named catalogue stage, not a measured speed or a proven optimal handling setup. Aerodynamic-looking parts are not assigned invented physics benefits. The catalogue's total of nine supercars is why eleven sports models complete the set; the extra models are not mislabeled as supercars.

## Save flow and compatibility

1. Open a save and enter **Garage → Custom builds**. Browse all designs or filter by class/theme.
2. Inspect the build sheet and optional geometry study. The packaged thumbnails and sheets remain usable without the external 3D service.
3. Enable Experimental, then select **Choose garage**. The existing import review offers a free spot in an owned garage by default. With no free spot, replacement must be explicitly selected. Planned-but-unsaved new garages must be saved first, as with other shared imports.
4. A trial of the complete garage change runs against the selected save. The review retains the build's name and geometry picture. **Add to my changes** stages it; Undo removes the staged addition.
5. **Save edits**, then export/send back through the normal platform workflow. Vehicle registration, owned-now status and compendium behavior match ordinary garage adds.

The presets can be tuned further using the existing Mod shop after saving. Twenty choices does not mean bypassing garage capacity or the editor's overall vehicle limit. The built-in generic import path can still accept ordinary shared cars independently of this collection.

## Reproduction and evidence

Stock reference: [DurtyFree/gta-vi-data-dumps, vehicles.json](https://github.com/DurtyFree/gta-vi-data-dumps/blob/d8c6bc8dfaa7c1456336f5fdaf74aca85a457e13/vehicles.json), commit `d8c6bc8dfaa7c1456336f5fdaf74aca85a457e13`. Its README identifies build `1.0.2.1`; that is the source's version claim, not proof that the user's installed game has the same metadata.

3D source: [Save Garage asset manifest](https://savegarage.dev/assets3d/manifest.json). `tools/streetbuilds/model-evidence.json` records the exact manifest SHA-256, selected configuration per build, own-model geometric parts, missing assembly words, and whether each chosen livery can be displayed. The live source can change; inspect changes before regenerating evidence.

```sh
.venv/bin/python tools/streetbuilds/generate.py /path/to/pinned/vehicles.json --check
.venv/bin/python tools/streetbuilds/render.py /path/to/assets --inspect-only
# Optional: download referenced GLBs and render the twenty geometry studies.
.venv/bin/python tools/streetbuilds/render.py /path/to/assets --fetch
.venv/bin/python -m pytest tests/test_streetbuilds.py -q
.venv/bin/python tools/check_street_builds.py --assets /path/to/assets
```

Generation refuses ambiguous part names rather than choosing a hash arbitrarily. Rendering refuses a selected rim/aero part without geometry on that model. No network download happens during ordinary preset generation or import.

## Validation and open work

- **43 new engine checks passed:** all 20 exact portable import/export round trips; model identity and record CRC; every selected mod reads back; repeated application does not duplicate cars; ownership/compendium changes match stock adds; native tyre/size preservation; Neon exception; rejection of occupied destinations, corrupt codes and unsupported wheel words; explicit replacement.
- **End-to-end browser check passed:** 20 cards, class filters, failed-load retry, Experimental gate, actual 3D rendering, destination trial, staged Undo, two additions, save/reload/export, original file unchanged, no JS errors. Layout checked at 1440, 1024, 768, 600, 390 and 320 pixels.
- All 20 geometry studies rendered with the existing viewer; contact-sheet inspection completed. No inference of in-game livery appearance or collision fit is made from those images.
- `node --check ui/app.js`, Python compilation and `pip check` passed.
- **Full project suite:** 3,164 passed, 309 skipped, 42,452 subtests passed, **one pre-existing failure** in 369.62 seconds. `tests/test_redesign_153.py::TaskFirstEdit::test_open_a_save_is_a_button_on_connect_and_download` requires the literal `${localButton()}` in `viewPSConnect`; the existing custom home button uses `data-act="open-local-pick"`. The same failure was reproduced on main's `e60ba868` before this feature. Its assertion was not weakened or skipped. The real open/import/save/export button flow passes the browser checks.
- **Wider layout regression passed:** 13 editor sections, Help, Credits, PS5 transfer pages, platform selection and Xbox transfer pages at five widths; no JavaScript errors.

Outstanding product work: obtain console delivery/cold-load results for the builds; capture actual livery/finish screenshots; time acceleration/top-speed on fixed routes and game versions if speed claims are desired; investigate a persisted protection mechanism only with a verified field/load path. These are validation gaps, not hidden implemented features.

Outstanding engineering debt: the approximately 20k-line UI and 7k-line API modules make cross-feature changes harder to isolate; frontend checks partly inspect source strings; continuous integration currently emphasizes the Windows distribution path. These pre-existing issues merit a separate refactor/CI effort. This change adds a small catalogue module and reuses established writes rather than expanding the save format.
