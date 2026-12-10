# Military vehicles and parts from other cars

> **Update — v0.6.1:** An Xbox delivery crash was reported after a monster-wheel swap. Unsupported Marshall wheel transplants are now blocked, and Garage offers targeted wheel recovery. The earlier preview/write tests below are historical save-format evidence, not gameplay validation. See [Wheel recovery](WHEEL-RECOVERY.md).

Research checked 9 December 2026. ViceCitySaves uses Save Garage 1.56.0 at `1ce831edcaaba47e45a57733a44b97c83ffeb064`. This report distinguishes source-code support, player reports and our own synthetic-save checks. We have not tested these changes in the game on a console.

## What is possible

The pinned engine already supports complete builds for all **eight vehicles classified as Military** in its catalogue. It also has two different cross-car part systems. ViceCitySaves now exposes the military builds in a dedicated **Garage → Military** page and adds **Merge Cars → Wheels & tyres**, including a Marshall shortcut when the loaded asset catalogue contains its wheel geometry.

This does not establish that every vehicle can be delivered on every game version, or that a Marshall tyre transplant gives another car the Marshall's suspension, collision shape and handling. Those remain separate questions.

## Military vehicles

| Vehicle | Model | Separate Armed build | Native special-vehicle path |
|---|---|---|---|
| APC | `2189d250` | Yes | No |
| Buzzard | `2f03547b` | Yes | No |
| Cargobob | `fcfcb68b` | No | No |
| P-996 LAZER | `b39b0ae6` | No | No |
| ’92 Patriot | `d80f4a44` | Yes | Yes |
| Rhino Tank | `2ea68690` | No | Yes |
| Ridgway | `45990315` | No | Yes |
| Valkyrie | `a09e15fd` | Yes | No |

“No separate Armed build” does not mean a vehicle can never fire. For example, the LAZER has no distinct weapon-part preset, yet an Xbox player reported its weapons working. There is also an Armed SeaSparrow in the Aircraft class outside this eight-vehicle list.

### How delivery works

For vehicles without a normal story garage listing, the engine puts a road car's inventory item on the garage row while retaining the requested military model and its complete part record. ScooterBrothers lists the road car's name; the vehicle record describes what is delivered. The alias is an inventory/delivery technique, not a runtime spawn script. The game could normalize or reject that mismatch on a later build.

The special-vehicle path can use the native item for the Rhino, Patriot and Ridgway. A road-car listing is optional there. The Ridgway has a complete generated build but no recorded PS5 confirmation in the pinned source.

1. Open the save, then **Garage → Military** and enable **Experimental**.
2. Select the vehicle. Check its assigned free spot and, where offered, road-car listing.
3. Select **Armed** if the vehicle offers that option. For the Patriot, the inherited Armed control is part of the road-car delivery path.
4. Save edits and export/send the edited save.
5. In the game, request delivery outside in open space. If an alias was used, select that road car's name in ScooterBrothers.

The existing ownership, free-spot and phone-capacity checks still apply. Boats, trains, props and held-back crash cases are not made callable by this page. Opening a small garage containing an aircraft or oversized vehicle can cause collisions or explosions. Test on a copy of the original save.

### What players actually reported

- [Issue #45](https://github.com/NotHGM/save-garage/issues/45) discusses ownership/listing mismatches and the native Rhino path. See the [implementation discussion](https://github.com/NotHGM/save-garage/issues/45#issuecomment-7278403449) and [later PS5 report](https://github.com/NotHGM/save-garage/issues/45#issuecomment-7285834527).
- In [issue #195](https://github.com/NotHGM/save-garage/issues/195), an Xbox player reported armed Buzzard and Valkyrie weapons working. The [maintainer's response](https://github.com/NotHGM/save-garage/issues/195#issuecomment-7499395112) says switching weapons only briefly on the ground is likely game behavior; the save stores parts, not weapon-wheel availability. Select the weapon before takeoff.
- The [same player reported the LAZER working](https://github.com/NotHGM/save-garage/issues/195#issuecomment-7499544163), with the same switching limitation. Earlier delivery-crash reports remain relevant.
- The pinned app records a PS5 LAZER that arrived and flew but did not fire and stayed below about 30,000 feet. This is an observation from that test. The claim that removing the tracker fixes its height limit is **unverified**; the fork's explanatory text now says so.

Relevant implementation history: [callable-model restriction after crash reports](https://github.com/NotHGM/save-garage/commit/ffb1c50f2fb48429bb0175eebc8fffaace3d4f8e), [armed part builds](https://github.com/NotHGM/save-garage/commit/afabbafbc5140fd5f991a4400c541e6a05fc0a1f), [Armed control](https://github.com/NotHGM/save-garage/commit/ce8e9e6dae63421fabe2455cb85cb1a6d27e841e).

## Parts from other cars

There are three routes, with different limits:

| Route | What it writes | Appropriate use |
|---|---|---|
| Mod shop, normal parts | Parts/options listed for the receiving model, including shared rims and wheel-size options | Ordinary customization |
| Mod shop → Parts from other cars | A checked donor part for a supported slot; mount/bone metadata grades compatibility | Bumpers, spoilers, body details and other catalogued swap slots |
| Merge Cars / My Mods | Donor part words plus removal of the receiving car's parts in that slot | Broader experiments, including separate rim and tyre geometry |

The checked swap table covers 27 slots and 6,505 parts. “Fits” is a metadata judgment about slots/mounts, not proof that a player tested that combination. The broader My Mods route can write parts outside that table. It still refuses protected tracker/marker words, updates record checksums and preserves unrelated save sections.

The My Mods implementation was [ported from expcodes](https://github.com/NotHGM/save-garage/commit/3fda6e86c4f8871301e08aa240c7fbd3209f34ce). ViceCitySaves preserves that attribution and uses the inherited write path. The new wheel panel is navigation and catalogue selection, not a replacement save-format implementation.

### Marshall wheels on another car

The ’20 Marshall model is `49863e9c`. Its regular Rims catalogue contains the same 452 shared rim options as the Banshee. Choosing a shared rim while browsing the Marshall does **not** identify the monster truck's tyre geometry. Its extra unnamed wheel-size option also does not, by itself, establish a known monster-wheel scale.

The route worth testing is:

1. Start with a car parked in an owned garage and a complete editable part record.
2. Open **Garage → Merge Cars → Wheels & tyres** and load the 3D catalogue.
3. Use **Browse Marshall wheel parts** if enabled. Select donor **tyres** and **rims** separately where the catalogue offers them.
4. Review the pending changes, save and test in the game. Keep the original save so the experiment is reversible.

The new picker reads actual named wheel slots from both the donor's mod table and configuration-only stock parts. This matters because factory tyres may have a configuration entry without a normal shop-mod entry. It filters out parts without model geometry and protected words. It does not manufacture hashes or silently substitute generic rims when Marshall data is absent.

**Preview fitment is not saved fitment.** `ui/viewer3d.js` moves donor wheels to the receiving car's wheel positions and raises the displayed car to accommodate larger tyres. Those are JavaScript scene transformations. They are not suspension height, tyre grip, collision clearance or handling fields in the exported save. A visually convincing preview can still clip, revert or handle incorrectly in the game.

The first direct Python request to `https://savegarage.dev/assets3d/manifest.json` returned HTTP 403. The actual app's Chromium browser subsequently fetched it successfully. We inspected the real manifest, generated `2026-12-07T19:35:56Z`, SHA-256 `6572f2eed6caa9c5450f80efc2c946d6cb4f0a7e20ef48ace74cd248fc2b862f` (UTF-8 text captured through Chromium).

It explicitly associates these parts and meshes with the Marshall:

| Slot | Part | Mesh entry |
|---|---|---|
| Tyres (`85be39be`) | `d651eac4` | `68984187@lf_lr_rf_rr` |
| Rims (`5fbd8e4d`), configuration 0 | `08eee0a0` | `8232bb5f@lf_lr_rf_rr` |
| Other rim variants | `1979189d`, `1ad78475`, `66a19d20`, `8a20641d` | Separate wheel meshes in the manifest |

The complete Banshee donor used in our fixture starts with rim `65930fdf` and tyre `e00aa295`. The tested swap replaces those words with the Marshall configuration 0 rim and tyre while retaining the Banshee's model identity. This establishes a concrete save-edit route using actual part metadata. **It still does not establish the final appearance, clearance or handling in the game.** The UI also has an unavailable-data explanation for a missing/disabled asset catalogue.

### Newer fitment research

The expcodes [`MY-MODS.md` at commit `2740dc02304e77296f329c8640db0dd16d676741`](https://github.com/expcodes/save-garage/blob/2740dc02304e77296f329c8640db0dd16d676741/MY-MODS.md) describes a newer Car Editor Studio with tyre radius/width, rim offset, wheel spacing and camber work. It uses existing game option words rather than arbitrary floating-point values. It requires separate HQ car files that are not included in that repository.

That document reports one PS5 fitment test applying, while front/rear and the largest changes did not fully match the preview. Its handling controls have still narrower gameplay evidence. This is promising further research, not enough evidence to import the entire newer studio blindly or advertise a finished monster-truck conversion. No new handling/fitment writer from that branch is included in this change.

## Verification and scope

`tests/test_vicecity_vehicles.py` verifies all eight military aliases, four armed military builds, three native special builds, read-back model identities and checksums, idempotency, a known Ganado-to-Banshee part write/undo, preservation of unrelated sections, actual Marshall wheel-word replacement/undo, and selection from a separate synthetic manifest including configuration-only tyres. These are save-format and UI-data checks, not gameplay simulation.

`tools/check_vicecity_vehicles.py` exercises the actual local app with a synthetic file and the live asset catalogue: import, Military selection, Armed APC, Marshall rim/tyre selection on a Banshee, responsive layout, save, reload, export and parsing of the exported records. See [the validation report](VICECITYSAVES-VALIDATION.md) for completed run results. The live-catalogue check requires access to the asset host.

The save writer, model data and experimental restrictions remain upstream's. The fork adds a focused Military page, a wheel donor workbench, clearer evidence wording and regression coverage. It does not claim universal delivery, working weapons on every model, or a console-tested monster-wheel conversion.
