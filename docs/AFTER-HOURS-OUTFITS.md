# After Hours outfit collection

Wardrobe → Saved outfits → **After Hours** offers 20 new recipes for Jason and 20 for Lucia. These are coordinated combinations of existing clothing, costume and NPC pieces. They do not add new assets, grant an exclusive rarity tier or make a character invisible.

## Controls and limits

- **Add outfit** stages one recipe through the existing Outfit editor.
- **Select** and **Add selected** stage only the chosen recipes.
- **Add all that fit** fills free visible slots in collection order. Any recipes that do not fit remain selected. Repeated clicks skip matching outfits already saved or staged.
- The game exposes **10 saved-outfit slots per character**. Hidden slot `a1205245`, the active outfit, occupied slots and slots reserved by other pending outfit edits are not overwritten. A deliberately cleared slot may be reused.
- A bulk operation has one **Undo** step. **Review / save** opens a staged outfit in the existing editor. The normal validation, backup and save path remains in use.
- Collection titles belong to the app; in-game these use the existing generic **Outfit** text label.

## Trunk assignment is not implemented

The game allows five trunk outfits per character, but the save mapping for those assignments remains unverified. The collection therefore gives the actual in-game steps: save the edit, load it, use **Add to trunk** at a wardrobe, and change at the car trunk. No automatic trunk success is reported and no speculative trunk data is written.

The four uploaded story-save snapshots were checked privately. Both characters have the same ten saved-outfit inventory entries, all in wardrobe list 4 at slot `2d09b655`, with no child inventory rows or additional decimal GUID occurrences. These entries do not establish a trunk mapping. No personal save, account identifier or private research file is included in this commit.

To identify that mapping reliably, the next useful evidence is a controlled pair: save before assigning an outfit to a trunk, then assign exactly that outfit and save again without other intentional changes. Existing source/hash searches did not provide a verified field to write.

## What has and has not been verified

Every recipe passes the existing garment/body/slot/state checks and writes through `outfiteditor.apply`. The only allowance is `allowUnwritten` for costume/NPC pieces; no recipe enables `acknowledgeUnverified` or `allowUntested`. Known refused pieces and incompatible-body pieces remain refused.

Before the 1.57.0 integration, the original 40 recipes were also checked individually against all four uploaded story saves (160 write/read, existing-outfit preservation and idempotency checks, in memory). The revised Orange Protocol recipe has synthetic write/read validation and a regenerated actual-model preview; it has not been retested on those private snapshots. Synthetic tests cover simultaneous batches of ten for both characters, unchanged unrelated sections, duplicates, occupied/hidden/active slots, pending story picks, selections and batch undo.

**None of these new combinations has been tested in-game.** Saved Outfits can remove masks; changing from a trunk has preserved some masks/tanks in prior project tests. Mascot heads can disappear even from a trunk. Costume pieces can clip or be dropped by the game. No invisible-body recipe is advertised; a missing model region or an outfit disappearing from the wardrobe is not proof of player invisibility.

The card images were rendered with `ui/viewer3d.js` and the existing public model manifest, including the manifest's tint and occlusion metadata. They are model studies, not game screenshots. Some assets omit textures or use a shared model, and the viewer does not apply every saved wear state. In particular, some footwear is occluded in previews. Abyss King's merman tail is an ornamental mesh with visible leg clipping, which its card states explicitly. `ui/assets/afterhours/models.json` records the actual model paths for every recipe.

## Recipes

### Jason

| Look | Direction | Design |
| --- | --- | --- |
| Dead Channel | Tactical | Armoured skull face, SWAT separates and arm pads: a broken superhero silhouette. |
| White Noise | Tactical | White flight suit, white balaclava and motocross boots with dark gloves. |
| Hazard Pay | Tactical | Turnout coat and trousers with a gas mask and an air tank for a contaminated rescue look. |
| Pressure Drop | Tactical | Black wetsuit, pale diving mask and air tank with white motocross boots. |
| Last Flight | Tactical | A zombie pilot: green flight suit, decomposed face and black tactical gloves. |
| Red Ritual | Creature | Wooden demon face over black tactical separates and dark costume gloves. |
| Moon Breach | Creature | Werewolf head on a white flight suit with white racing boots. |
| Bunny Business | Creature | Rabbit head, reflective track jacket and dark cargos with oversized novelty footwear. |
| Swamp Signal | Creature | Monster head with green flight gear and an olive air tank. |
| Antler Unit | Creature | Antlers above a surgical mask, with SWAT separates and gloved hands. |
| Pink Static | Neon | Pink mascot body, skull face and white boots: an intentionally mismatched synthetic creature. |
| Toxic Grid | Neon | Lime and blue motocross jersey with SWAT trousers, white boots and an olive gas mask. |
| Vice Vandal | Neon | Neon jersey and dark cargos with a red creepy face and flaming-skull high tops. |
| Redline Revenant | Neon | Red racing jacket, zombie face and white motocross boots over dark cargos. |
| Mirrorball Menace | Neon | Diamante skull tee and metallic-star hockey mask with oversized costume hands. |
| Abyss King | Surreal | Merman tail over dark trousers with a wooden demon face. An ornamental tail, with visible leg clipping in the model study. |
| Containment Breach | Surreal | Monster face above a lab coat and blue scrubs: the experiment escaped. |
| Eagle Response | Surreal | Oversized eagle head on rescue turnout gear. Mascot heads may disappear even at a trunk. |
| Afterparty Ghost | Surreal | Navy pyjamas, pale ski mask, red top hat and oversized costume shoes. |
| Orange Protocol | Surreal | Orange mascot head over green flight gear, with a black air tank, tactical boots and gloves. Rebuilt for 1.57 because the old orange body does not appear in-game. |

### Lucia

| Look | Direction | Design |
| --- | --- | --- |
| Dead Channel | Tactical | Cyborg face with a black unitard, police belt and high-heeled combat boots. |
| White Noise | Tactical | White unitard and pale balaclava under a clinical lab coat, with dark gloves. |
| Hazard Pay | Tactical | Turnout gear, full respirator and a silver tank for a contaminated rescue look. |
| Pressure Drop | Tactical | Aquamarine unitard, pale diving mask and silver air tank with tactical boots. |
| Last Flight | Tactical | Monster face with a racing jacket, leather trousers and black combat heels. |
| Red Ritual | Creature | Burgundy halter dress with demon horns, costume claws and black combat heels. |
| Moon Breach | Creature | Monster face and claws on a pale unitard, with a black belt and combat boots. |
| Bunny Business | Creature | Red rabbit masquerade mask with a sequin blazer and jeans, finished with combat heels. |
| Swamp Signal | Creature | Monster face over an aquamarine unitard, with green air tank and dark boots. |
| Horned Enforcer | Creature | Demon horns above a skull bandana, black unitard and police belt. |
| Pink Static | Neon | Fuchsia unitard and cyborg face, with dark gloves and combat heels. |
| Toxic Grid | Neon | Dirt Bike jersey and muted red cargos with a cyborg face and racing gloves. |
| Vice Vandal | Neon | Silver sequin bustier and ruby red shorts with a monster face, demon claws and combat heels. |
| Redline Revenant | Neon | Red racing jacket and leather trousers with a flame hockey mask and costume claws. |
| Mirrorball Menace | Neon | Silver sequin bustier and black sequin jeans with a cyborg face and iridescent heels. |
| Abyss Queen | Surreal | Icy blue halter dress with pale diving mask, silver air tank and iridescent heels. |
| Containment Breach | Surreal | Cyborg face and demon claws with a lab coat, purple scrubs and shoe covers. |
| Infernal Response | Surreal | Demon horns and claws on firefighter turnout gear, with a skull bandana. |
| Afterparty Ghost | Surreal | Patterned onesie and pale balaclava, with a police belt and high-heeled combat boots. |
| Service Error | Surreal | A cyborg maid: uniform dress, fishnets, costume claws and combat heels. |

## Reproduce validation and model studies

```sh
python -m unittest discover -s tests -p 'test_*outfit*.py'
python -m unittest discover -s tests -p test_afterhours_looks.py
python -m unittest discover -s tests -p test_modded_looks.py
python -m unittest discover -s tests -p test_costume_pieces.py
node --check ui/app.js
python tools/afterhours/render.py /path/to/manifest.json /path/to/model-cache
```

The renderer needs Python Playwright and Chromium. It downloads only missing assets from the project's existing `savegarage.dev/assets3d/` host. `--ids` can rerender a subset without losing the other model-inventory entries.
