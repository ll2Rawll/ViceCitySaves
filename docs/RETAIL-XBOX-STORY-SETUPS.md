# Story mode menus on a retail Xbox Series X|S

Research and preview • 12 December 2026 • ViceCitySaves 0.8.4 with Save Garage 1.57.0

**Can a second Xbox app add a live mod menu to GTA VI?** I found no supported path on an unmodified console. A menu that pops up over active gameplay needs a way to draw in that session, receive input and hand a selected action to the game. No verified save record, Xbox app service or game integration I found supplies those three capabilities.

## Why Bandit can load Minecraft mods

[Bandit Launcher](https://github.com/veroxsity/JavaUWP/blob/11278f919accf53cce8d1f906e6d57b49814ffe8/README.md) runs in Xbox Developer Mode. Its [architecture](https://github.com/veroxsity/JavaUWP/blob/11278f919accf53cce8d1f906e6d57b49814ffe8/docs/ARCHITECTURE.md) describes one UWP process. It verifies ownership, downloads Minecraft files, embeds the Java runtime and starts the game in that process. This gives its mod loaders a place to run.

Microsoft's [Xbox mode documentation](https://learn.microsoft.com/en-us/windows/uwp/xbox-apps/devkit-activation) explicitly covers retail Series X|S consoles. Retail games cannot run in Developer Mode. Leaving Developer Mode restarts the console. A developer app cannot stay alongside the retail copy of GTA VI through that switch.

Publishing a retail companion would solve distribution only. [Xbox background tasks](https://learn.microsoft.com/en-us/windows/uwp/xbox-apps/system-resource-allocation) have specific uses such as background audio. [UWP app services](https://learn.microsoft.com/en-us/windows/uwp/launch-resume/how-to-create-and-consume-an-app-service) require an interface provided by an app. I found no public GTA VI service for creating menu entries or executing story-mode commands. The [Game Bar widget SDK](https://learn.microsoft.com/en-us/gaming/game-bar/overview) describes a Windows overlay. I found no equivalent public API for a retail Xbox app to draw on the game.

## What the game files showed

| Candidate | Evidence and limits |
| --- | --- |
| The phone's News tile | The [phone menu project](https://github.com/gabeparra/gta6-phone-menu) replaces the tile while the game runs on a modified PS5. The examined Xbox story records contain News article IDs and flags, SIM and contact state, themes, ringtones, album IDs and photo membership. I found no loadable app definition or custom action in those records. |
| Xbox-labelled mod menus | [ScriptHook VI's supported platform](https://github.com/modpapi/scripthook-vi) and [MandyMenu](https://github.com/tsuremen2/MandyMenu) describe the Xbox build running on Windows. The Xbox executable version alone cannot establish console compatibility. |
| A built-in Cheats screen | The [Xbox build 930 enums](https://github.com/ragetools/vi-natives/blob/main/enums/b930.json) include UI_SCRIPT_EVENT_CHANNEL_CHEATS_MENU and INPUT_ENTER_CHEAT_CODE. These describe an event channel and an input. The [documented flow](https://github.com/Eizovoid/GTA-VI-61-CheatCodes-Unlocker) is to view unlocked codes in Progress → Cheats, then enter the displayed sequence on the in-game phone. No evidence showed a custom callback saved with an entry. |
| ScriptFlow | Saved command rows in the samples hold IDs, activation counts and result state. The four slots contained 560, 892, 817 and 817 such rows. No tested row supplied a controller binding, instructions for drawing a new menu or a selectable action. Changing mission flow blindly risks breaking progress. |
| List menus and active cheats | In the [746-program Xbox catalogue](https://github.com/ragetools/vi-data/blob/main/scripts.json), HUD list-menu open and insert calls belong to the shared program. Cheat status calls occur in the shared story program. A call site establishes that running game logic uses a function. It does not establish that the function can be called by a save. |
| Load Game | The editor already reads and writes a title, slot index, time and completion data. The preview creates distinct named copies and verifies the gameplay payload and both Xbox headers. Loading any of these replaces the entire active state. Only an Xbox test can confirm the displayed title and gameplay. |

## Cross-checks

I checked four story saves with 82 sections each and 843 distinct field hashes in the decoded samples. I compared the numeric values and names from the Xbox UI and input enums with the decoded keys and values. The Cheats menu channel and the named cheat input hash had no direct match. A bare match for input index 582 occurred inside a stats array in each file. Other menu-related numeric matches also occurred in stats. A matching number without matching context is insufficient evidence for a working binding.

I scanned the [public Xbox decompilation](https://github.com/q8j-dev/gta-6-decompile/tree/63a8050170fcc8ce56dbbf81d8b141711d4eca4a) and all 18 files in the [free-roam PS5 script snapshot](https://github.com/Kieron-Austin/GTA6-Decompiled-Scripts/tree/65fc5aa9a23cd75c3e4c6b5c67b35124573bac13) for the candidate names and numeric representations. The PS5 scripts had recognizable pause, phone and progress event references, plus active-cheat bookkeeping in the shared story script. I did not find the missing link from a saved field to a new interactive menu. This is a partial reconstruction across different game builds. Unresolved names, computed identifiers and missing scripts limit any negative finding.

The [61-code reference](https://github.com/ozsofts/gta6-cheats-reference/blob/main/data/cheats.json) matches 61 of the editor's button sequences. Super Jump lacks equivalent evidence and is excluded from new grants. Existing unlocks remain. The reference describes holding LB and tapping RB after opening the phone. Some PS5 references describe holding both shoulder buttons. Follow the prompts in your Xbox build. Using a cheat can disable saving and achievements for the session. Unlocking an entry alone does not activate it. See also the [save editor maintainer's explanation](https://github.com/NotHGM/save-garage/issues/317#issuecomment-7620323541).

## Using the preview

1. Protect current progress in an independent manual save. Create a separate expendable manual slot in game. Record its title, time and slot. Never use the only copy of your progress. An autosave can change after you load a snapshot.
2. Fully quit the game, allow cloud sync, and use Xbox in the preview to download fresh saves. Sending and receiving require connectivity even if you later play offline. Save a timestamped backup.
3. In **Operations → Story setups**, choose the source and a different spare. If the format keys are missing, use the editor's existing key setup first. Give the setup a short name, such as Midnight Run.
4. Combine time, supported refuels, experimental Cal and Mandy appearances, and the 61 documented phone-code unlocks. Early use is a separate option because its shared story flag can expose other post-story menus. For an exact copy, leave all options unchanged.
5. **Prepare local copy** writes the editable download. Additional normal edits can be applied to that copy in Edit. Review all pending saves before choosing **Send to Xbox**. The source remains unchanged by the copy operation. Any other pending changes will be included if you send.
6. Relaunch and let Xbox sync. Select the spare explicitly in **Load Game**. Look for the VCS title and verify one clear change such as time. If the title is missing or the save is ambiguous, stop before saving over anything. Keep the original manual save and backup.

Tested with synthetic storage and test keys, including three separately prepared copies of real save data, verified readback, unchanged originals and a simulated restore. This preview has no live-game connection. No physical Xbox, live upload, Windows execution or in-game title rendering was tested.
