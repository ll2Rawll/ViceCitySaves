# Native feature parity ledger

Baseline: `d847c4a6`. **Every row is planned, not implemented or verified.**
Source symbols refer to the baseline `ui/app.js` unless another file is named.
The machine inventory supplies their exact locations and fingerprints.

Each row must acquire: native module/component, fixture ID, interaction test,
payload/engine assertion where it edits data, screenshot/state coverage, and result.
A link or label is not implementation. A capability unavailable in a particular save
must explain why and preserve its conditions; hiding it is not parity.

All editable families require applicable empty/loading/error/offline/read-only/busy,
clean/draft/saved/recovered states, keyboard operation, localisation and validation.
Rows sharing a component may share tests, but their feature-specific behavior remains
explicit. Dynamic action attributes in the source inventory need manual disposition.

## Application, navigation and lifecycle

| ID | Capability / native destination | Behavior to retain | Baseline source |
|---|---|---|---|
| APP-01 | Home and recent work | Real empty state, local open, PS5/Xbox choice, recent saves, capability/help links | `viewConnect`, `openLocal`, `recentList`, `ui/platform-choice.js` |
| APP-02 | Workspace and save switcher | Actual platform/title/slot/time, unreadable and decrypting slots, each save's drafts, section counts | `viewEdit`, `sortedSlots`, `onState` |
| APP-03 | Section navigation | All 14 sections and task shortcuts; preserve location/scroll/focus across refresh | `SECTIONS`, `TASKS`, `sectionNav`, `renderMain` |
| APP-04 | Feature search | Existing feature/alias index, direct section/subsection/help destinations, keyboard shortcut | `findIndex`, `findResults`, `findGo` |
| APP-05 | Change review | Grouped old/new values, additions/removals, save identity, edit warnings, review details | `renderPending`, review helpers |
| APP-06 | Undo and discard | Operation-specific undo, all changes discard, no source-file overwrite, restored drafts | draft helpers, `dropDrafts` |
| APP-07 | Save and batch save | Only saveable changes, engine job/error result, partial batch completion and per-save failure | `afterEdit`, `jobDone`, `patch-many` actions |
| APP-08 | Copy edits | Destination selection, format/capability/capacity checks, compatibility transformations | copy dialog/actions, `gaMerge` |
| APP-09 | Draft recovery | Original-based draft keys, debounce, flush before close, exact matching save, unsupported shape feedback | `seedDraft`, `dkState`, `dkFlush`, `engine/drafts.py` |
| APP-10 | Problems and notifications | Persistent error, context, next step, reveal/copy details, retry only where supported | `problemOf`, `problemCard`, `toast`, `SGProblem` |
| APP-11 | Background jobs | Real progress, stage history, wait/power/account states, stall hints, cancel, logs | `renderJob`, `STAGES`, `renderStall` |
| APP-12 | Preferences and locale | 13 languages including English, RTL Arabic, quality/experimental/expanded state, predictable new native defaults | `ui/i18n.js`, storage-key inventory |
| APP-13 | Help and legal | All help topics, usage, credits, asset licences, fork notice and upstream support links | `viewHelp`, `viewUsage`, `viewCredits`, `openSupport` |
| APP-14 | Updates and restart | Checks, notes, progress/error, compatible bundled update, carry drafts across restart | update helpers, `reloadForVersion`, `takeCarry`, Python bootstrap |
| APP-15 | Windows window | Native caption controls, snap, resize, DPI, close/busy/dirty protection, external link policy | `engine/desktop_shell.py`, `desktop_startup.py` |
| APP-16 | Process supervisor | Single instance, readiness, token/origin, owned children, lifeline, log/error paths | `Backend`, `windows_lifecycle.py` |

## File and console workflows

| ID | Capability / native destination | Behavior to retain | Baseline source |
|---|---|---|---|
| IO-01 | Local import | Choose file/folder/ZIP; inspect multiple candidates; supported/unsupported/invalid formats | `openAnyFile`, `folderUpload`, `folderZip`, `foundBox` |
| IO-02 | Recent/history library | Reopen original/edited/recovery copy, dates, reveal folders, deletion with existing rules | `showRecent`, `recentList`, `deleteLocalItem` |
| IO-03 | Platform conversion | Source/destination selection, keys, original base-file/folder selection, slot mapping | `platState`, `destBody`, `platBaseFile`, `platBaseFolder`, `keysAction` |
| IO-04 | Local export/return | Correct format/name, native Save As, selection identity, atomic destination write, export success vs console return | `platExport`, `localFileAction`, `returnPanel` |
| IO-05 | Encrypted local files | Inspection, file/folder open, sign-in/key requirements, decrypt, re-encrypt and export | `encFile`, `encOpen`, `encPanel`, `encExport` |
| IO-06 | Backups and recovery | Offline backups, original restoration, snapshots, recovery copy into slot, repack | `recoverIntoSlot`, `snapshotNote`, recovery actions |
| PS-01 | PS5 discovery | Automatic/manual console selection, network/firewall status, discovery errors | `viewPSConnect`, firewall helpers |
| PS-02 | Sign-in and providers | Device flow, countdown, external browser, cancel/sign-out, provider/backup/pool/own-worker configuration | `viewSignin`, `ownPanel`, sign-in error maps |
| PS-03 | Pairing | Existing pairing, remember/forget, repair and timeout instructions | `viewPair`, remember-pairing actions |
| PS-04 | Download | Console power prompt, account/title choice, selective/deferred decryption, cached reuse | `viewDownload`, `accountPicker`, `decryptSlot`, pending decrypt |
| PS-05 | Send to console | Preflight keys/cloud checks, delete/overwrite qualifications, user-data selection, IPv4/IPv6, encryption and receipt completion | `viewSend`, `keyCheck`, `uploadNetworkHelp`, `sentBack` |
| PS-06 | Transfer recovery | Stalls, no-files and power-state recovery, retry/sign-in paths, original restore | `uploadNoFilesHelp`, `powerStuckHint`, error/help maps |
| XB-01 | Xbox introduction | Windows/architecture availability, experimental acknowledgement, account requirements | `ui/xbox-download.js: intro`, broker state |
| XB-02 | Xbox account | Open Xbox app, check/confirm identity/game, readable failures, no password flow invented | `pageBody`, Xbox dispatch |
| XB-03 | Xbox download/operations | Full backup, saved timestamp, open download/backup dirs, keys, open editor | `saveList`, `pageBody` |
| XB-04 | Xbox save placement | Imported file/folder, choose source/target slot, exact replacement explanation | `placePanel`, `place` action |
| XB-05 | Xbox upload/restore | Explicit upload warning, close-game requirements, fresh backup, conflict detection, verified read-back, restore | `sendPage`, `nothingToSend`, `UPLOAD_WARNING` |
| XB-06 | Xbox failures/leave | Retry semantics, partial failure, account/session reset, safe switch away | `update`, `problemHtml`, Xbox actions |

Console operations remain Python implementations. Automated state replays must not
sign in to real accounts, alter cloud saves, or impersonate physical-console testing.

## Overview, money, weapons and inventory

| ID | Capability / native destination | Behavior to retain | Baseline source |
|---|---|---|---|
| ED-01 | Overview | Actual progress, characters and account summary; section shortcuts; no demo values | `panelOverview`, `taskHub` |
| MO-01 | Money balances | Bank, Family Savings, cash, stash, per-save fields/caps, exact parsing, old/new values | `panelMoney`, `cell`, `fromDisplay` |
| MO-02 | Money extra options | Stack opt-in, spendability repair, max/reset, unavailable explanations | `stacksOn`, `repairOn`, money actions |
| MO-03 | BuckMe reserve | Combined total, checking/pending split, exact payment chunks, account-tier checks, preview/review | `reserveCard`, `reserveReceipt`, `reservePreview` |
| WE-01 | Ammo | Existing ammo types, fill/max/reset, missing-ammo experimental action | `panelAmmo`, `missingAmmoSection`, `onMissingAmmo` |
| WE-02 | Guns | Character-specific ownership, select/add, limits, experimental/trunk behavior | `gunsSection`, `onGun`, `gunsExpSet` |
| WE-03 | Special weapons | Standout, legendary and armory variants, per-character selection, bulk and undo | `standoutSection`, `legendarySection`, `armorySection` |
| WE-04 | Weapon gear | Finishes, parts, use/remove/reset and invalid variant repair | `ggPanel`, `onGunGear`, `wdFixVariants` |
| WE-05 | Consumables | Character inventories, grouped items, supported refill caps, missing items | `panelConsumables`, `consumablesSection`, `onCons` |

## Wardrobe and appearance — both characters

| ID | Capability / native destination | Behavior to retain | Baseline source |
|---|---|---|---|
| WD-01 | Clothing catalogue | Search/categories/filter/grid/list, owned/picked state, character and item limits, bulk/reset | `wdMain`, `wdList`, `wdFiltered`, `wdAddAll` |
| WD-02 | Style and extras | Shoes, jewellery, tattoos, phone/style items and available categories | `WD_STYLE_SET`, `wdOffered`, `ttMain` |
| WD-03 | Garment browser | Variant families, colors, thumbnails, wear state, naming, game/NPC classification | `gg3WdList`, `w3eItems`, `w3eStatus`, `ui/garmentsearch.js` |
| WD-04 | Saved outfit collection | Catalogue/story/owned filtering, add, clear, replace, choose slot, limits, trunk data | `ofMain`, `ofSlotPlan`, `onOutfits`, `onOutfitSlot` |
| WD-05 | Story outfits | Grouped story looks and actual availability; slot planning and preview | `ofStory`, `ofStoryGroups`, `ofStoryRow` |
| WD-06 | After Hours collection | **20 Jason + 20 Lucia** looks; individual/all staging, capacity and replacement rules, real saved/trunk results | `mdLoad`, `mdStage`, `ofModded`, `mdCollectionHtml` |
| WD-07 | Custom outfit editor | Slot/piece selection, add/remove/reset/undo, compatibility/refusal details, save validation | `oeMain`, `onOutfitEditor`, `oeGate`, `oeBlocking` |
| WD-08 | Outfit 3D | Character assembly, garment hiding/layers, pose/camera, piece selection, quality/backdrops | `w3d*`, `w3e*`, `ui/viewer3d.js` |
| WD-09 | Outfit share/import | Text/file/clipboard, multiple looks, target character/slot, preview, validation, experiment opt-in | `osh*`, `ui/outfitshare.js` |
| WD-10 | Outfit artwork | User image upload/removal, existing images, generated thumbnail fallback, provenance | `oaLoad`, `oaUpload`, `oaRemove`, `outfitPreviewHtml` |
| WD-11 | Barber and salon | Hair/style/color, facial hair, brows/lashes, character-specific choices and reset | `wdBarberStage`, `bbSection`, `onBarber` |
| WD-12 | Nails | Manicure/pedicure/color, remove/keep, supported inventory representation | `wdNailsStage`, `nlSection`, `onNails` |
| WD-13 | Tattoos | Add/remove, owned/new/other lists, per-character limits and review | `ttMain`, `ttOtherList`, `onTattoo` |
| WD-14 | Story hair and repairs | Lucia's story hair/color, inventory repair, shop cosmetics removal, remove clothes | `shBlock`, `wdFixInventory`, `wdRemoveShops`, `wdRemoveClothes` |
| WD-15 | Equip tools | Hash lookup and validation, equip/unequip, current-item state, proper character/slot | `eqMain`, `eqLookup`, `onEquip` |

An “add all” control must report slot/headroom limits and the actual planned result.
It cannot promise that forty outfits fit into fewer supported saved-outfit slots.

## Garage — every existing tab

| ID | Capability / native destination | Behavior to retain | Baseline source |
|---|---|---|---|
| GA-01 | Your garages | Owned locations, occupancy/capacity, loose/personal/impounded/phone cars, filters, spot selection | `gaGarages`, `gaMineBody`, `gaLooseWhere` |
| GA-02 | Vehicle actions | Add/remove/replace/move, valid destinations, ownership, explicit replacement, undo | `gaPlan`, `gaMoveSim`, `gaAdd`, `gaReplacePick` |
| GA-03 | Plates | Two-part encoding, word forms, paste/IME/input limits, preview and exact round trip | `gaPlateField`, `gaPlateInput`, `gaPlatePaste`, `gaParsePlate` |
| GA-04 | Upgrades and state | Supported upgrades, sirens, spec, owners, tags and tracker handling | `gaUpgradeCtl`, `gaSirenCtl`, `gaSpecCtl`, `gaOwnerTracker` |
| GA-05 | Mod shop | Model-specific slots/options, own/shared parts, names, stock reset, finishes/liveries/size/stage controls | `geEditor`, `geSlots`, `geOptions`, `geSelect` |
| GA-06 | Checked donor parts | Donor search, compatible slot/mount metadata, force opt-in, exact warnings | `gePsSection`, `geForeign`, `geForceCtl` |
| GA-07 | Merge Cars / My Mods | Donor selection, raw/known part words, put/drop, presets, clean leftovers, randomise, pin and undo | `mmEditor`, `pmPanel`, `pmAct`, `mmRandom` |
| GA-08 | Wheels and recovery | Actual donor rims/tyres, native recipes, **Marshall transplant guard**, targeted recovery | wheel picker, `gaWheelRecovery`, `gaRestoreWheels` |
| GA-09 | Add a car | Full catalogue, classes, search/filter, config/look, destination, owner, delivery aliases | `gaAddCar`, `gaModelList`, `gaPickList` |
| GA-10 | Custom car builds | All **20** car designs; sheets, supported upgrades, preview, select/validate/place/undo | `streetBuildTab`, `streetBuildAct` |
| GA-11 | Custom BMX builds | All **6** BMX designs, actual matched donor pair data, fit-study caveats, import/save/export | same curated flow, `engine/bmxbuilddata.py` |
| GA-12 | Military | All **8** military models, supported Armed choices, native/alias paths and placement checks | `vcMilitary`, `gaCallSelect`, `gaCallSlotOnly` |
| GA-13 | Police & emergency | Groups, variants, config/paint/siren choices, real source words, destinations and bulk selection | `gaPolice`, `gpEditor`, `gpTargetBar`, `gpAddAll` |
| GA-14 | Edition & special | Edition/special/standout/mission looks, real availability, make-room logic | `gaEditions`, `gaSpecials`, `gaStandouts`, `gaStandoutMakeRoom` |
| GA-15 | Garages/properties | Available/owned/experimental categories, grants and resulting capacities | `gaProperties`, `gaGive` |
| GA-16 | Vehicle share/import | Portable text/file/clipboard, multiple builds, target selection, trial/check, plate/name, export | `vshTab`, `vshTrial`, `vshRead`, `onVsh` |
| GA-17 | Garage 3D | Config/parts/hidden bodies, cameras, colors, donor fit, lights, quality, assets/retry | `geMount`, `geLoad`, `gpMount`, `openM3d`, `garage3d.js` |
| GA-18 | Garage constraints | Save-size/autosave, phone/property/item headroom, unsupported model/build, missing records | `gaEstimate`, `gaSummary`, `gaAddBlock`, `gaNeedsExp` |

## Progress, world, maps and advanced tools

| ID | Capability / native destination | Behavior to retain | Baseline source |
|---|---|---|---|
| PR-01 | Stats | Featured stat groups, units, totals, owner, typed limits, original/reset/max | `panelStats`, `boostPlan`, `updateTotal` |
| PR-02 | All stats | Search, named/game/varying filters, large-list behavior, exact numeric types | `panelAll`, `filteredStats`, `allRows`, `SAFE_MAX` |
| PR-03 | Completion checklist | Categories, per-line pick, finish-all, blocked/inapplicable lines, preview result and errors | `panelCompletion`, `setLine`, `pickEverything`, `schedulePreview` |
| PR-04 | Collectibles | Categories, cards/sets, flamingo inspection, supported repair variants | `collectibleParts`, `cardRepair`, `flamingoInspection` |
| PR-05 | Activities and medals | Activity-specific choices, shooting-range courses/tiers/medals, counts/unlocks | `activityParts`, `rangeCourses`, `pickCourses` |
| PR-06 | Story/missed events | Missed-event selection and supported story repairs, exact prerequisites/explanation | `missedEvents`, `storyFixes` |
| PR-07 | Heists/hideouts/gangs | Intel/preparation, watches, held states, clear options, experimental filtering | `heistIntel`, `heistPrep`, `hideoutWatches`, `gangClear` |
| PR-08 | Other progress | Robberies, stunt choices, side missions, optional tasks, left-to-play feedback | `robberyParts`, `stuntGroups`, `optionalTasks`, `leftToPlay` |
| PR-09 | Cheats | Existing unlock and early-use opt-ins; preserve evidence/known non-working entry distinctions | `cheatParts`, `onCheatFlag`, cheat research |
| PR-10 | Trophies | Individual/all picks, prerequisites, levels, shared completion/stat effects | `panelTrophies`, `setTrophy`, `setAllTrophies` |
| WO-01 | Character world values | Health/armor/skills/levels/weight/body/capacity; exact capability gates | `characterGroups`, `characterGroup`, `weightField`, `bodyField` |
| WO-02 | Relationship/criminal profile | Character selection, choices/levels, review, dependent data | `relationshipGroup`, `profileField`, profile actions |
| WO-03 | World/map/radio/phone | Available time/discovery/world switches, radio/phone fields and supported raw options | `panelWorld`, `mapGroup`, `radioPhoneGroup` |
| TP-01 | Teleport planning | Character/location, coordinates, floor/ground/height validation, preview vs apply | `panelTeleport`, `tpWork`, `tpSetMarker`, `onTeleport` |
| TP-02 | Interactive map | 2D/3D switch, pan/zoom, terrain levels, markers and selection | `tpMount`, `ui/teleport-map.js`, `ui/teleport-gamemap.js` |
| TP-03 | Places and layers | Place/vehicle search, category layers, nearest results, completed state and jump-to | `mp*`, `ui/teleport-places.js` |
| AD-01 | Save data explorer | Section tree/path expansion, raw typed fields, edit constraints, append/load, exact path identity | `panelData`, `sdOpen`, `onRaw` |
| AD-02 | Fix a problem | Existing repair routing, preconditions, explanations and retained recovery links | `panelFix`, repair helpers |
| AD-03 | Cloud/wardrobe checks | Inspection results, supported fixes, busy/error/no-problem states | `cloudMount`, `cloudDraw`, `wdcMount`, `wdcDraw` |

## Shared graphical behavior

| ID | Capability | Required native parity |
|---|---|---|
| GX-01 | Asset service | Same configured catalogue origin; no player save/account data in asset requests; size/URI/extension checks |
| GX-02 | Asset loading | Progress, stall/timeout/retry, cancel stale selection, cached and offline behavior |
| GX-03 | Quality | Existing quality tiers and explicit downgrade path, backdrops and settings |
| GX-04 | Assembly | Vehicle recipes and merges; character skeleton/garment binding; correct hidden nodes and colors |
| GX-05 | Viewport controls | Pointer/keyboard camera control, reset, angles, pose, selection, focus and resize |
| GX-06 | Resource lifecycle | Bounded cache, no offscreen rendering loop, device-loss handling, release on close |
| GX-07 | Preview evidence | Keep approximations and limitations visible at relevant controls; render transformations do not enter save payloads |

## Closure procedure

1. Turn each row into an implementation result with actual files and test IDs.
2. Review each named function and action candidate in `source-inventory.json`; map it
   to a row or mark it as an implementation detail replaced by a tested native component.
3. Review computed action families and all event handlers manually. Counts alone
   cannot demonstrate parity.
4. Exercise all 23 patch categories plus binary/import/export routes, using the
   unchanged Python engine as the serialization/validation reference.
5. Record unavailable physical-console checks separately. A simulated transfer must
   not be reported as a successful PS5/Xbox transfer.
6. Release only with no unresolved user-facing capability. Retaining the old web app
   as a reference during development does not satisfy an unfinished native row.
