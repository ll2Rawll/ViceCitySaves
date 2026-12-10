# Drone-race protection, god mode and active cheats

Research date: **10 December 2026**. Target: GTA VI offline story mode on an unmodified **Xbox Series S or X**. Editor inspected: ViceCitySaves `3e5d854` / v0.6.1.

## Result

**No verified save-only way to start a fresh game session with permanent invincibility, permanently disabled wanted levels, or selected cheats already active was found.** The runtime functions exist, and an interrupted activity could plausibly leave protection enabled. The unproven step is making a saved record cause the game to restore that protection after loading.

That is a specific missing connection, not proof that every possible save-triggered route is impossible. The most useful remaining candidate is **persistent activity state that a shipped script consumes on load**. It needs either the relevant load/cleanup code or a successful, repeatable cold-load experiment before it becomes an editor feature.

No new protection toggle was added. A valid JSON edit, a successful export, or an unchanged file checksum test cannot establish that the Xbox game will apply an effect. No physical console or before/after player captures were available for this investigation.

## The supplied glitch report

The supplied [TikTok short link](https://www.tiktok.com/t/ZPNEkt94c/) resolves to [@skziaclips, video 7717512677735550238](https://www.tiktok.com/@skziaclips/video/7717512677735550238). The public page metadata describes a 29-second clip and includes the caption:

> “There's a God Mode glitch in GTA 6… but it didn't work for me. Did Rockstar patch it or am I doing it wrong?”

The page and caption were accessible; the actual video media returned HTTP 403. **The footage was not watched or transcribed.** The push-at-drone-race-start sequence comes from the user's report, not independent observation here. The caption does not establish a successful reproduction, the console/build, wanted suppression, or persistence after reloading. It also does not prove that the glitch was patched.

Supplementary web searches did not yield an independently verifiable success/reload demonstration. Some search services returned a challenge or irrelevant results; those are not evidence against the glitch. GitHub research provided the concrete technical evidence below.

## What the source establishes

### 1. Xbox scripts for both parts of drone racing exist

The pinned Xbox `xboxsx-930` [script catalogue][scripts] contains 746 programs, including:

| Program | Hash | Functions | Direct `SET_ENTITY_INVINCIBLE` calls |
|---|---|---:|---:|
| `dronerace` | `0x77F08DCA` | 264 | 0 |
| `droneracinghub` | `0xD934E3EC` | 290 | 1 |

Neither lists a direct call to `SET_PLAYER_INVINCIBLE`, `_SET_WANTED_SUPPRESSED`, `SET_MAX_WANTED_LEVEL`, `_SET_FORCE_LAW_IGNORE_PED` or `STAT_SET_CHEAT_IS_ACTIVE` in this metadata.

**These are direct call counts, not an execution trace.** Imported shared code, delegates or another script can apply protection. The hub's one entity-invincibility call does not tell us whether its target is the player, the drone or another entity.

The public [PS5 decompiled-script dump][dump] contains 18 programs captured during free roam, but neither drone program. Five relevant shared/shop/game-mode bodies were inspected locally. The author reports imperfect decompilation, including unresolved operations and `stack_underflow`. This is not a complete drone-race start/abort/cleanup implementation, and a matching program hash does not prove identical behavior on Xbox.

### 2. Real runtime protection functions are present

| Function | Evidence | What it does not establish |
|---|---|---|
| `SET_PLAYER_INVINCIBLE`, `0x7FB384F8DD8F14DF` | [Native listing][player-native], medium-confidence label, three catalogue call sites in `motelambulance` | A serialized player-invincibility field or a load trigger |
| `SET_ENTITY_INVINCIBLE`, `0x3BD903475A3C78C9` | [Native listing][entity-native]; shared script calls with both `1` and `0` | Which entity the drone hub protects, or how to persist it |
| `_SET_WANTED_SUPPRESSED`, `0xBD98CF676638B3A1` | [Native analysis][wanted-native] and [reconstructed handler][wanted-handler] | A save field that restores the runtime setting |
| `_SET_FORCE_LAW_IGNORE_PED`, `0x8A9EF83DB9739893` | [Low-confidence analysis][ignore-native] of a ped law-component byte, set and cleared by scripts | Verified permanent player immunity from wanted levels |

The wanted handler calls `sub_143e952a0`. Its [reconstructed implementation][wanted-bit] changes bit 7 of the runtime global `g_14a1e8940`. The native analysis identifies readers that suppress crime incident creation while that bit is set. This is meaningful evidence that wanted suppression exists. A runtime global's address is **not** a JSAV offset, field hash or something the editor can write into a save to invoke the function.

In the shared PS5 script, `func_991818` contains entity-invincibility calls with both `1` and `0`. Other shared functions restore a maximum wanted level of `5`; one requests `6`. This supports investigating temporary state and cleanup. It does not identify the drone exploit: the relevant function contains decompiler errors, and its relationship to the drone activity is not established.

### 3. The player save schema stores health, with some unknown fields

The Xbox [parser schema][structs] describes `CPlayerPedSaveStructure` (`0x8E1147AE`) with seven fields and an empty `CBaseSaveObject` base:

- `fHealth`, `fMaxHealth`, `Position`, `ProjDecalPerSessionRandomSeed`, and `DiscoverableMemoryData`.
- An unresolved `uint` (`0x4E97DF33`) and an unresolved `bool` (`0x2B1468F0`).

There is **no explicitly identified protection field in this type**. The unknown fields and other save systems prevent turning this observation into proof of impossibility. Randomly toggling the unknown boolean would not establish its meaning or safety.

ViceCitySaves' [World editor][world] writes finite `fHealth` values from 1 to 250 and restores armour to its recorded maximum. These values can still be depleted. Setting a very large number, infinity or NaN is not a demonstrated substitute for damage immunity.

The Save Garage maintainer's [response to issue #198][issue198] also distinguishes saved health from live invincibility and reports no known save-side invincibility switch. That is relevant maintainer evidence, not a universal proof against an undiscovered activity-state route.

### 4. Unlocking cheats is supported; activating them on load is not established

The inspected [cheat writer][cheats] sets the `0x02` unlock mask in `UnlockItemPackedDataArray` and completes the corresponding challenge tracker. The optional early-use story marker is separate. It does not write a selected-active-cheats list or install a recurring callback.

The catalogue includes **No Fall Damage**, **Body Armor**, **Unlimited Focus**, **Raise Heat Level** and **Raise Wanted Level**. It contains no mapped all-damage god-mode or never-wanted cheat. No Fall Damage should not be advertised as protection from bullets, fire, explosions or drowning. The existing 61/62-entry uncertainty remains documented in the [cheat report](VICECITYSAVES-CHEAT-RESEARCH.md).

The original [61-cheat unlocker][unlocker] explicitly separates persistent unlocks from entering the button sequence in gameplay. Its separate **Mission AutoSaves with Cheats** option is a [PS5 `eboot.bin` patch][patch] with version-specific executable addresses. That is not a save-editing implementation for stock Xbox, and allowing a save to be written does not by itself prove that active effects are serialized into it.

`STAT_SET_CHEAT_IS_ACTIVE` is another misleading candidate. The [native research][stat-native], [wrapper][stat-wrapper] and [reconstructed implementation][stat-impl] show a boolean at `+0x200c` and activation time at `+0x2010`. The function takes **no cheat ID**. Its observed implementation records cheat activity; it does not enable a particular effect. The shared-story script calls it from `func_9ca8d`, whose decompilation also contains an unresolved stack operation.

## Working hypothesis and revisions

1. **A direct saved god-mode switch:** no identified field or reader was found. Unknown fields remain unresolved; finite health is not the switch.
2. **Set “cheat active” and choose a cheat:** the inspected API records activity, while the editor's saved lists control unlocking. Neither provides a verified effect-selection path on load.
3. **Write the runtime wanted-suppression bit into the save:** the address belongs to a running process. No matching serialization and restoration path was identified.
4. **Persist an interrupted activity:** still plausible. A race might enable player protection, then an interruption could skip cleanup. For a save-only implementation, some persisted state must cause the shipped load path to reapply or retain it. The relevant script bodies and successful cold-load captures are missing.

The glitch could work for an entire running session yet disappear when the game exits. Conversely, if a legitimate manual save restores it after a full quit, that would be strong new evidence worth tracing. Neither outcome was demonstrated here.

## Xbox experiment that can resolve the remaining question

Use a spare manual slot on the same installed game version. Record Series S/X, game version, character, mission progress, race location, exact trigger steps and whether saving is available. Keep the untouched baseline.

1. **Baseline:** save in normal free roam before attempting the glitch. Confirm ordinary damage and wanted response.
2. **Idle control:** repeat a normal save without attempting the glitch. This helps separate clocks, position and ordinary background changes from candidate state.
3. **Normal activity control:** start and exit the same drone activity normally, then save if allowed.
4. **Successful glitch capture:** only after independently observing the effect, try a manual save. Check damage resistance and wanted suppression separately. Record any unavailable save command rather than assuming the game saved the state.
5. **Cold-load check:** fully quit GTA VI, remove its Quick Resume entry if present, relaunch, and explicitly load the new manual slot. Do not start the race again. Repeat the same damage and wanted tests.
6. **Persistence check:** if it survives, save again, quit and reload once more. Character changes, deaths, mission transitions and other activities are separate tests; success once does not mean “always on.”

Quick Resume is not a save-persistence test because it can retain the running process. Check several damage types separately; a fall-damage effect alone is not god mode. Check wanted behavior where ordinary police response is demonstrably available; simply seeing no stars in an isolated area is inconclusive.

If the effect survives step 5, compare the decrypted captures structurally, subtract changes also seen in controls, and trace the remaining candidate records to their game-side readers. Then transplant only the evidenced change into a fresh copy of the baseline and repeat the cold-load test. Reverting that change should remove the effect. Repeat independently on both console models before claiming both are supported.

If the effect does not survive, it rules out **simple persistence of that reproduction**, not every possible save-triggered route. Further work would need the actual drone-race start/abort/load logic or another proven saved-state trigger. No arbitrary production-save experiments are justified by the current evidence.

## Reproducing this source audit

The [read-only audit script](../scripts/audit_protection_sources.py) verifies pinned metadata hashes, lists the player save fields, counts direct native references across the Xbox catalogue, and optionally locates literal native-hash calls in locally downloaded decompiled scripts. It never opens a player save or writes game state.

Download the pinned metadata linked below, then run:

```sh
python scripts/audit_protection_sources.py \
  --structs /path/to/b930.json \
  --scripts /path/to/scripts.json \
  --decompiled-dir /path/to/decompiled-scripts \
  --out /path/to/protection-audit.json
```

`--decompiled-dir` is optional. The checked-in [audit result](research/godmode-source-audit.json) records the exact inspected source hashes and deliberately reports `save_to_protection_path_verified: false` and `gameplay_or_reload_verified: false`.

Validation completed: pinned metadata audit; 15 existing synthetic cheat-unlock tests passed, including preservation of unrelated save data, separate early-use behavior, idempotency and invalid-layout refusal. These tests validate editor transformations. They do not validate the glitch, game-side protection or Xbox persistence. No binaries from third-party mod/patch projects were executed.

## Follow-up: December 8 Xbox update and additional routes

The user reports the newest Xbox update released December 8. Its exact package version has not been supplied. The public native and reconstructed-engine repositories both have December 8 commits, but a repository commit date does **not** establish that the executable dump matches that game update. Continue treating `xboxsx-930` compatibility as unconfirmed. The schema includes `CMasterVersionSaveStructure.labeledBuildVersion` and `saveVersion`; an actual save can provide additional format information, although these fields alone do not identify every executable revision.

The follow-up expanded the source audit to six decompiled programs, adding `gamemodes.story000` (`prog9_0e8e47d1.c`, SHA-256 `033b7d0b0f7bd3f96bd86b300221879e504a750fda6ac0afe2a819e0e227eb70`), and added three protection functions to the report:

- [SET_ENTITY_PROOFS](https://github.com/ragetools/vi-natives/blob/a8b349159fd28da7a86da203204b39dc5d92173c/natives/ENTITY/SetEntityProofs.md), `0x9076F4470511F663`. The published in-game test reports separate player protection against bullets (`0x01`), fire (`0x02`), explosions (`0x04`), collisions/falls (`0x08`) and melee (`0x10`). `0xFF` blocked all five tested kinds; the meanings of the upper three bits remain unknown. This is a runtime mask, **not an identified save key**. Drowning and every possible death mechanism were not established by that report.
- [SET_ENTITY_CAN_BE_DAMAGED](https://github.com/ragetools/vi-natives/blob/a8b349159fd28da7a86da203204b39dc5d92173c/natives/ENTITY/SetEntityCanBeDamaged.md), `0x46F179E0F2F92ADD`.
- [SET_POLICE_IGNORE_PLAYER](https://github.com/ragetools/vi-natives/blob/a8b349159fd28da7a86da203204b39dc5d92173c/natives/PLAYER/SetPoliceIgnorePlayer.md), `0x3CDC5451252F7504`, with an inferred-high label. Police ignoring the player is not automatically equivalent to disabling every wanted-level or mission trigger.

Neither drone program lists a direct call to these three functions. Shared code contains proof-mask applications and removals, but no verified load-triggered player-protection edit was recovered.

### Save loading and persistent effects

The catalogue locates all 110 direct calls to `_REGISTER_SAVE_DATA_STRUCT` and all 15 direct calls to `_REGISTER_SAVE_DATA_CALLBACK` in four available programs: `shared`, `shared.story000`, `gamemodes`, and `gamemodes.story000`. These registrations show the shipped scripts supplying the save/load handlers. They do not show a save supplying a new callback.

A supplementary local trace interpreted nearby `GLOBAL_OP_126` operands as candidate module/function references and followed explicit `func_*` calls. Including the twin registration native yielded 279 candidate delegate slots, of which 229 resolved to supplied function bodies. None of the directly resolved paths reached the eight selected protection natives. **This is an incomplete static trace, not a gameplay test or proof of absence:** the operand interpretation is inferred; some imports are missing; 184 candidate paths contain unresolved/indirect operations; 13 contain `stack_underflow` markers; and deferred event dispatch or later update handlers can change behavior. Getter and setter roles also remain unresolved for some registrations.

For example, the candidate post-load callback `shared::func_160844` dispatches an event using type index `17892`. Without the corresponding type/dispatch mapping, that event cannot be identified as a protection trigger. Using that index as an invented JSAV key would not reproduce the callback.

Two additional saved-state candidates were inspected:

| Candidate | Additional evidence | Remaining limit |
|---|---|---|
| Player boolean `0x2B1468F0` | [ViceHex's independent analysis](https://github.com/spk-c/ViceHex/blob/d122c85844764ba5f3dc2895e74489691af6c92a/docs/SCRIPT_LAW_RESEARCH.md) reports it already true in four ordinary save copies. | Setting it true cannot responsibly be presented as a discovered invincibility switch. Its meaning is still unresolved. |
| `ScriptLaw` / `HeatRequestSaveData` | The same project reports all-zero identifier records in ordinary saves; its [position/heat research](https://github.com/spk-c/ViceHex/blob/d122c85844764ba5f3dc2895e74489691af6c92a/docs/WORLD_POSITION_RESEARCH.md) explicitly distinguishes stored heat records from a wanted-level meter. | Zeroing identifiers is not a demonstrated never-wanted edit. No protection-restoring reader was identified. |
| `ScriptItemEffect` / `ItemEffectSaveData` | Named saved records exist; the script-name database identifies `ItemEffectSaveData` as type hash `0xF3EC43BE`, distinct from the JSON member hash `0xAF2DD1C2`. | No saved effect identifier and load handler applying player immunity were recovered. The name alone does not establish that arbitrary runtime effects can be inserted. |

**Next required evidence:** an untouched decrypted Xbox story save from the user's current build, and, if the glitch can be reproduced and saved, a matching capture made with the effect active. These can narrow candidate records; establishing activation still requires a successful cold-load test and a reversible, minimal transplant. No speculative protection patch or new app toggle was shipped in this follow-up.

[scripts]: https://github.com/ragetools/vi-data/blob/83e3ab27f58fd6afef54bd1ba0d0a09052468b33/scripts.json
[structs]: https://github.com/ragetools/vi-natives/blob/a8b349159fd28da7a86da203204b39dc5d92173c/structs/b930.json
[dump]: https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/tree/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13
[player-native]: https://github.com/ragetools/vi-natives/blob/a8b349159fd28da7a86da203204b39dc5d92173c/natives/PLAYER/SetPlayerInvincible.md
[entity-native]: https://github.com/ragetools/vi-natives/blob/a8b349159fd28da7a86da203204b39dc5d92173c/natives/ENTITY/SetEntityInvincible.md
[wanted-native]: https://github.com/ragetools/vi-natives/blob/a8b349159fd28da7a86da203204b39dc5d92173c/natives/LAW/_SetWantedSuppressed.md
[wanted-handler]: https://github.com/q8j-dev/gta-6-decompile/blob/63a8050170fcc8ce56dbbf81d8b141711d4eca4a/src/americas/src/sub_story/game/peds/peds_143e91e30.c
[wanted-bit]: https://github.com/q8j-dev/gta-6-decompile/blob/63a8050170fcc8ce56dbbf81d8b141711d4eca4a/src/americas/src/sub_story/game/peds/peds_143e952a0.c
[ignore-native]: https://github.com/ragetools/vi-natives/blob/a8b349159fd28da7a86da203204b39dc5d92173c/natives/LAW/_SetForceLawIgnorePed.md
[world]: ../engine/world.py
[issue198]: https://github.com/NotHGM/save-garage/issues/198#issuecomment-7527732468
[cheats]: ../engine/challenges.py
[unlocker]: https://github.com/Eizovoid/GTA-VI-61-CheatCodes-Unlocker/blob/f85d6662009ed0c5e2fda4c2ea88251e9da3a18c/README.md
[patch]: https://github.com/Eizovoid/gta-vi-ps5-patches/blob/main/Mission%20AutoSaves%20with%20Cheats/PPSA38500.xml
[stat-native]: https://github.com/ragetools/vi-natives/blob/a8b349159fd28da7a86da203204b39dc5d92173c/natives/STATS/StatSetCheatIsActive.md
[stat-wrapper]: https://github.com/q8j-dev/gta-6-decompile/blob/63a8050170fcc8ce56dbbf81d8b141711d4eca4a/src/americas/src/sub_story/game/audio/audio_14447bf60.c
[stat-impl]: https://github.com/q8j-dev/gta-6-decompile/blob/63a8050170fcc8ce56dbbf81d8b141711d4eca4a/src/americas/src/sub_story/game/streaming/streaming_141c9ad10.cpp
