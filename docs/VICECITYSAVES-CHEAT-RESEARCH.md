# Cheat unlocks in ViceCitySaves

Research date: 9 December 2026. Code audited: ViceCitySaves `12b11fa`, based on Save Garage `1ce831edcaaba47e45a57733a44b97c83ffeb064` / engine 1.56.0.

## Finding

The requested capability already exists in our copied engine and interface. After opening a real save, go to **Completion → More you can do → Cheats → Unlock all 62 cheats**, then review and save the edits. Search for **Cheat unlocks** is another entry point. This is not available in the read-only Cloud preview.

However, the label “62” overstates the evidence for working in-game cheats. The original unlocker maps 61. The extra entry, Super Jump, was later described as inactive by its discoverer and the original unlocker's author. A better ViceCitySaves presentation would expose **Unlock all supported cheats (61)** prominently, with the disputed entry excluded from that action. No new save-format reverse engineering is needed for the 61-entry selection.

This research adds reproducible engine checks and documentation. It does not change the application's current 62-entry action or claim physical console verification.

## Evidence and the 61/62 discrepancy

| Evidence | What it establishes | Limit |
|---|---|---|
| [EizoVoid's unlocker README](https://github.com/Eizovoid/GTA-VI-61-CheatCodes-Unlocker/blob/f85d6662009ed0c5e2fda4c2ea88251e9da3a18c/README.md) | 61 mapped controller cheats; author reports tests on PPSA38500, game 01.002.001 and 01.002.002, firmware 13.60; unlocks persist in the chosen story save | Community author report, not our hardware test; this tool's transfer method differs from Save Garage |
| [Original mapping](https://github.com/Eizovoid/GTA-VI-61-CheatCodes-Unlocker/blob/f85d6662009ed0c5e2fda4c2ea88251e9da3a18c/src/cheats.csv) | Names, unlock hashes, tracker hashes and button sequences for 61 cheats | A data mapping cannot by itself demonstrate gameplay behavior |
| [Original patcher](https://github.com/Eizovoid/GTA-VI-61-CheatCodes-Unlocker/blob/f85d6662009ed0c5e2fda4c2ea88251e9da3a18c/src/early_cheats.py#L141-L241) | Unlock-state OR mask `0x02`, tracker completion, story marker, layout checks and verification | Sets the story marker automatically; our inherited engine makes that optional |
| [Save Garage's initial engine integration](https://github.com/NotHGM/save-garage/commit/bf085451fc18fe4a1ddf85bbf7cb302ebdc52baf) | Adopted the 61-entry mapping, with optional early-story use and selective IDs | Does not independently establish every in-game effect |
| [Earlier tracker-only failure](https://github.com/NotHGM/save-garage/commit/43846765e309b5ca93340302f89f7b642c48d759) | Reports that completing trackers alone did not unlock cheats on PS5 | Explains why completing challenges is not a sufficient implementation |
| [Save Garage issue 78](https://github.com/NotHGM/save-garage/issues/78) and [addition commit](https://github.com/NotHGM/save-garage/commit/dd98866075debb5d2b9f8ba999dbb5c354e469b4) | Super Jump's candidate hash was inferred from the naming pattern and found in save data | The proposal explicitly lacked a PS5 test |
| [Discoverer's subsequent correction](https://github.com/Eizovoid/GTA-VI-61-CheatCodes-Unlocker/issues/1#issuecomment-7347907300) | On 2 December, the discoverer reported that Super Jump was a dead/leftover entry, did nothing in-game and did not appear in menus | A reported negative result, not our independent reproduction |
| [Original author's response](https://github.com/Eizovoid/GTA-VI-61-CheatCodes-Unlocker/issues/1#issuecomment-7349684917) | EizoVoid agreed with the inactive-entry assessment | No platform/version matrix accompanies that comment |
| [Unmerged original-unlocker PR](https://github.com/Eizovoid/GTA-VI-61-CheatCodes-Unlocker/pull/2) | Proposed adding Super Jump, then closed without merging; main still maps 61 | Closure alone would not prove inactivity; the linked comments provide the reason |
| [Later Save Garage test-report summary](https://github.com/NotHGM/save-garage/commit/a078f29fe753cfe559b1409ebb9ae7c1e996ed4c) | Reports Nemzi unlocking all 62, while Nass could see cheats but not use them | Does not isolate Super Jump's effect, game version or whether early-use was enabled |

The source also contains inconsistent status descriptions: the UI and `read_cheats` say “tested”, while module comments and parts of the manual still describe Super Jump as untested. A broad “all 62 tested” statement should not be treated as stronger evidence than a specific later report that the extra entry is inactive. Neither the hash's presence nor a successful file round trip proves that the running game implements it.

I compared all 61 CSV rows with our `engine/cheatdata.py`: **every name, unlock ID, tracker ID and button sequence matches exactly**. The only additional local row is Super Jump (`5469bc9c`, tracker `0c7d4ae2`).

## How the unlock works

Cheats are stored as rewards in two related structures. The editor must update both:

1. Find each mapped cheat's unlock ID in `UnlockItemHashArray` (`c17a88eb`) and its same-index byte in `UnlockItemPackedDataArray` (`d681b464`). The known lists reside in code sections `6df5d2cf` and `7f587594`.
2. Set `state = old_state | 0x02`. This preserves other state flags. “Bit 2” in upstream prose means the mask with decimal value 2, not mask `0x04`.
3. Locate the corresponding tracker in cheat challenge set `d6d53427`, inside section `3000010d`.
4. For an incomplete tracker, set `isComplete = true` and replace `pSaveParam` with the empty completed parameter `{"$type":"0x209f39e2"}`. Already-completed trackers retain their existing parameters.
5. Rebuild and re-read the save. The engine verifies that only the requested values changed, preserves other sections, and returns an audit log.

The cheat trackers are separate from the eight ordinary challenge categories. We can unlock the mapped cheats without marking the player's actual combat, exploration, sports and other challenges completed, changing their counters, or forcing a 100% completion figure.

The existing `apply_cheats` supports both `"all"` and a list of mapped unlock or tracker IDs. Its older `{"trackers":"all"}` path only completes trackers and should not be used for an unlock button.

## Unlocking versus using before the ending

The separate story marker is `ca39875f`. The existing option **Let me use them before the story ends** ORs the same `0x02` mask into that marker. It defaults off and can be requested independently.

This is a shared progression marker, not an isolated “cheats allowed” switch. The source warns that it can expose post-story menus early. Keep it separate, visibly explained and off by default. A save with cheats listed but unusable before the ending may be affected by this gate, but the public reports do not establish that as the cause of every failure.

Unlocking does not activate the cheat's live effect. The reported in-game process on PS5 is: open the phone with D-pad Up, hold L1 + R1, then enter the displayed sequence. The game's own cheat-use warning, preserved by the app, says activating a cheat disables trophies and saving for that session. Unlocking save flags alone does not bypass those runtime restrictions. A separate executable patch advertised by the original project is outside this save-editing feature.

## Existing integration points

| Layer | Location | Role |
|---|---|---|
| Mapping | `engine/cheatdata.py` | 62 stored candidate rows, including disputed Super Jump |
| Read / validate | `engine/challenges.py:read_cheats`, `_cheat_records`, `_unlock_lists` | Counts, per-cheat state, layout validation, early-use marker |
| Write | `engine/challenges.py:apply_cheats` | Selective IDs, unlock bits, tracker completion, verification, log |
| Edit pipeline | `engine/savedit.py:apply` | Dispatches the Completion cheats request through the normal save workflow |
| UI | `ui/app.js:cheatParts`, `onCheatFlag`, `cheatReview` | Button, separate early-use switch, list, pending review and undo |
| Discovery | `ui/app.js` feature-search entry “Cheat unlocks” | Opens the existing section |
| Protocol | `docs/API.md`, “Cheats (Completion tab)” | Request shapes and refusal codes |

The actual existing button sends this through the regular `/api/patch` request:

```json
{"completion":{"cheats":{"cheats":"all"}}}
```

A supported-only action can reuse the same API with the **full 61-element list** of IDs from the verified mapping. The engine already accepts this shape; no new endpoint is required. For example, this is a valid single-cheat selection for Drunk:

```json
{"completion":{"cheats":{"cheats":["1dbf68a3"],"story_flag":false}}}
```

Do not hard-code file offsets. The current parser locates the structured records and refuses missing/duplicate IDs, mismatched arrays, invalid bytes, missing/duplicate trackers and unexpected tracker shapes. Even a 61-entry request currently requires all 62 known structural entries plus the marker to be present. A future save format without the inactive entry would require a separately validated parser change; blindly relaxing the check would be wrong.

## Recommended product change

1. Add a **Cheats** task card to the editor overview, opening a dedicated-looking section backed by the existing Completion machinery. Keep it easy to find without requiring the user to expand a long completion page.
2. Show **61 supported cheat mappings**, the save's actual unlocked count and **Unlock all supported cheats**. Derive the count from explicit mapping metadata rather than repeating a numeric label throughout the UI.
3. Tag Super Jump as **Disputed / reported inactive** and exclude it from the default action. If retained as an expert option, its label must say the save flag may have no game effect. Preserve the old `all` API behavior for compatibility until deliberately versioned.
4. Keep **Allow use before story completion** as a separate opt-in with the shared-marker explanation.
5. Make both actions drafts, with Review, Undo/Discard and Save; reuse the original backup/export/send-back flow. Distinguish “Selected”, “Saved locally” and “Sent back”.
6. Retain per-cheat names, effects, unlock requirements and input sequences. Search/filter by category and locked state would improve the 61-item list without changing the engine.
7. Use evidence-specific status text: “61 mappings tested by original author on the listed PS5 versions; this fork's file transformations tested synthetically.” Avoid labeling every platform and disputed entry as verified.

No “complete all challenges”, blanket stat inflation, account edits, custom trainer or new console helper is needed for this option.

## Validation performed

Added `tests/test_vicecity_cheats.py`: **15 passed**.

- Selected the 61 mapped entries through `savedit.apply` and independently checked that Super Jump, the story marker, ordinary challenge records, profile-award records and non-cheat save sections stayed unchanged.
- Verified unrelated bits survive `9 → 11`, including a change in JSON token width.
- Verified the current `all` action updates 62 stored entries and a second application changes nothing.
- Verified early-use alone changes only the requested marker, leaving cheats locked and trackers untouched.
- Demonstrated that the legacy tracker-only action completes records but leaves unlock bits unset.
- Tested seven malformed-layout cases and four invalid-request cases, all rejected.

Also exercised the existing application in Chromium against the real local engine, with a synthetic save:

1. Imported through Open a save.
2. Opened Completion → Cheats and verified the 62-entry button and off-by-default early-use switch.
3. Clicked Unlock all, inspected the actual patch request and saved through the pending-edit bar.
4. Exported and parsed the resulting bytes: 62 unlock flags and trackers set; story marker unchanged.
5. Verified the original import file was unchanged and closed the synthetic session.

Result: passed, with no uncaught browser exceptions. A screenshot is in `screenshots/cheat-unlock-research.png` (ignored by Git). This proves the existing path is connected to the real editor; it does not prove 62 working effects in GTA VI.

Reproduce the engine checks:

```sh
.venv/bin/pytest -q tests/test_vicecity_cheats.py
```

## Remaining evidence needed

For a release claim, test the 61-entry selection on a spare manual save before and after story completion on the intended game version/platform. Confirm the displayed unlock count, selected cheat effects, persistence after reload/restart, unchanged ordinary challenge and story progress, and the early-use option's menu effects. A specific Super Jump demonstration would be needed to overturn the inactive-entry report. No player saves, credentials, consoles or live game processes were used in this research.
