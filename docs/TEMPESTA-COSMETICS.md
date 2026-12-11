# Tempesta purple underglow and Cyberlines investigation

11 December 2026. This is save-format research, not a console compatibility claim.

## Result

The corrected `idk.zip` contains the requested **SARC0002** in
`0003/atoms/0000.bin`. The matching autosave is **SARC0015**, in
`0004/atoms/0000.bin`. Their Tempestas have identical part lists and bought-mod
rows. Both have all three purple underglow components and **Cyberlines 7**.

Purple underglow's part, item and inventory-slot mappings are established.
Cyberlines 7's pattern part is identified and optional **pattern-only transfer
experiments** are provided. Its complete purchase/color recipe is **not**
isolated. Nothing labels the other ordinary livery entry “Cyberlines”.

The Rust interface work remains paused. This branch adds optional import files,
a reproducible generator and tests; it does not change the app interface or its
built-in presets. No uploaded save, account data, private identifier or format
key is included.

## Purple underglow: exact saved values

| Position | Part word | Shop item | Tempesta inventory slot |
| --- | --- | --- | --- |
| Front | `3526364f` | `42b7407e` | `48c6e648` |
| Rear | `2ec0e71f` | `85845214` | `a10143a9` |
| Sides | `924557af` | `db27eec9` | `bea5b5ba` |

Each part is a u32 in the vehicle record's tag-1 part array. Each bought item is
a direct child inventory row under that vehicle, quantity **1**, equipped
**false**. The names independently reproduce all six part/item hashes:

```
cmn_lightmod_neonlights_front_purple
cmn_lightmod_neonlights_back_purple
cmn_lightmod_neonlights_side_purple
```

`joaat(name)` gives the part; `joaat("vehiclemod_" + name)` gives the item.
The inventory slot is:

```
joaat("slotid_vmod_" + model + "_base_lightmod_neonlight_" + direction)
```

Here `direction` is `front`, `back` or `side`. The plural **neonlights** in the
part name and singular **neonlight** in the slot name are intentional. For
another model the part/item pairs stay the same; the slot hashes must be rebuilt
with that model's internal name. Copying the Tempesta's inventory-slot hashes to
a BMX or Rhino is incorrect.

The slot suffixes also hash to the English table's “Underglow Front/Back/Side”
keys (`52b492a1`, `15ceb2aa`, `d0a6f538`). All three word/item pairs are present
in both new saves and absent from the older Tempesta. This supplies stronger
evidence than a visual color resemblance or a guessed native function.

This establishes **purple**. The generator refuses to replace an existing glow
entry because another color's old part must also be identified and removed.
It does not convert interior stitching, headlights or paint into underglow.

## Cyberlines: isolate the pattern and preserve other modifications

The new Tempesta contains `2f5d8514`, named **Cyberlines 7** by the upstream
catalogue extraction, in part group `46268fee`. It is absent from the old car.
The same catalogue lists this exact part for the Tempesta only. Its Vitello
Cyberlines 7 is a different part, `e8120e88`. The experiments use that native
version on the Vitello and the Tempesta part on the other models. Neither part
is listed for the BMX or the eight military models. The 3D/option catalogue
therefore does not prove cross-model rendering or texture alignment.

There is also an ordinary shared livery part `3283b29c`, item `6d4e4e82`, at
Tempesta slot `302c2bcd` (`slotid_vmod_tempesta_base_livery`). Its name and
relationship to the customizable pattern are unproven. It must **not** be
relabeled Cyberlines or copied as though it were the whole Cyberlines recipe.

The old/new comparison is the **same vehicle**, checked by GUID, serial and
record key without publishing those values. It changes **103 part values in and
78 out**, plus 32 new child rows. An elimination pass gives:

| Step | Added values |
| --- | ---: |
| Starting difference | 103 |
| Also occur on other models in the supplied saves | 79 |
| Remaining after the shared-value check | 24 |
| Confirmed unrelated among those 24 | 8 |
| Confirmed Cyberlines 7 pattern | 1 |
| Separate ordinary livery entry | 1 |
| Still unmapped among those 24 | 14 |

The eight confirmed unrelated values are the three purple light parts, exhaust,
steering wheel, spoiler, roll cage and interior stitching. Other positively
classified changes include wheel width/spacing, suspension, engine,
transmission, boost, tires, wear and the three Solid Matte paint-finish parts.
The anonymous [elimination report](TEMPESTA-COSMETICS-ELIMINATION.json) gives the
individual values, classifications and unresolved entries. Shared values are
not unique Cyberlines identifiers, but may still be visual dependencies; this
check does not establish that all 79 are irrelevant to the final appearance.

The app's cached 3D catalogue supplies a second useful separation: Tempesta
configurations **12, 17 and 24** have a customizable pattern in group `46268fee`
with **no ordinary livery part**. Configuration 25 has both. Thus customizable
patterns and ordinary livery entries are distinct. This supports testing the
pattern by itself; it does not establish every dependency of Cyberlines 7.

The minimal experiment swaps **only group `46268fee`**, preserving the target's
paint, wheels, upgrades, body parts, ordinary livery and every inventory row.
Only three of the 20 source car builds already contain a pattern in that group
(Furia, Banshee and Comet Retro); theirs is replaced, not stacked. A source with
multiple patterns is refused. The purple combination adds only the separately
verified three light parts and their rows.

The pattern's purchase row and the 14 remaining unique values have not been
fully decoded. They are left out of the experiment, not silently declared
unrelated. **A second upload is not required to prepare this minimal test.** A
controlled sample would still help investigate an exact copy of the donor's
colors/shop transaction if that becomes necessary after gameplay testing.

## Optional transfer files

| File | Changes to each source template |
| --- | --- |
| [Purple underglow](../extras/purple-underglow.sgvehicle.json) | Three light parts and their three matching rows |
| [Cyberlines 7 pattern](../extras/cyberlines7-pattern.sgvehicle.json) | One customizable-pattern selection; target paint retained |
| [Cyberlines 7 + purple](../extras/cyberlines7-purple.sgvehicle.json) | Pattern selection plus the three purple light parts and rows |

[`extras/purple-underglow.sgvehicle.json`](../extras/purple-underglow.sgvehicle.json)
and each of the pattern files contain 34 optional experimental variants:

- the existing 20 car builds;
- the existing six BMX builds;
- eight native military base builds, for save-format experiments.

Use **Garage → Import a shared car** and select this file. Select an individual
build and a free spot. These are **new vehicles**, not edits to an existing
vehicle or its trunk contents. The car/BMX builds retain their existing wheels
and upgrades. The Cyberlines files intentionally change their customizable
pattern while preserving ordinary liveries and paint. Existing ordinary
liveries may overlay the new pattern. These helpers apply only to the clean
factory/curated templates in the generator, not arbitrary owned vehicles with
unknown bought-pattern rows.

**Military limitation:** portable vehicle files do not preserve the military
panel's road-car delivery alias or its separate Armed request. These eight
variants are native base-model records, not replacements for the panel's armed
delivery builds. Serialization success does not establish that the game will
deliver them, fire their weapons or render neon lights on their geometry.
Aliased military export was explicitly refused by the existing `read_only`
guard; that guard has not been bypassed.

The tests exercise all **102 variants** (34 per file) through the existing writer: file and
share-code parsing, import into a synthetic garage, exact export/read-back,
record CRC, repeat application as a no-op, and preservation of sections outside
Inventory and Vehicles. They do **not** run GTA VI. A cold game load and another
in-game save are still needed to determine rendering and persistence on each
target model. There is no invented glow effect in the 3D preview.

Reproduce:

```
.venv/bin/python tools/cosmetics/generate.py --check
.venv/bin/python -m pytest -q tests/test_purple_underglow_imports.py tests/test_cyberlines7_imports.py
```

## Public evidence used alongside the user's save

- [Save Garage studio catalogue](https://github.com/NotHGM/save-garage/blob/381f458fe8096cbaddc3eef4947fb0f0f3eeedd1/ui/studio/studio-cars.json):
  Cyberlines pattern names and model-specific option groups. SHA-256:
  `8c70d8d0d2f1dceca02a28ee5739798a02768d1fbfc2a72f15060edaf3cdea10`.
- [Its generator](https://github.com/NotHGM/save-garage/blob/381f458fe8096cbaddc3eef4947fb0f0f3eeedd1/tools/gen_studiocars.py):
  explains the option and name relationships to the extracted game catalogue.
- [Paint-finish catalogue](https://github.com/NotHGM/save-garage/blob/381f458fe8096cbaddc3eef4947fb0f0f3eeedd1/engine/garagepaint.py):
  identifies the three Solid Matte parts independently of the customizable pattern.
- [English text tables](https://github.com/psviethoa/gta6-text-lang/blob/932ac7cd076d67017eab4272c4fa7429243da638/en-US.tsv):
  underglow slot labels and Cyberlines labels. SHA-256:
  `4df9364d92aa2e985c2a0ff3a209f8a2854d62120246441fd6faeb958e93803c`.
- [ViceHook research](https://github.com/0x000NULL/vicehook/blob/61ea9b70f4b6ed92b6d3639b09e44f038740b887/docs/MONEY-LOOKS-MOVEMENT.md):
  corroborates separate front/back/side light recipes. Its runtime-native notes
  are not treated as saved fields or evidence of purple cross-model support.

The extra downloaded catalogues and original saves remain outside version
control. Only the existing project's portable preset data and the newly
verified part/item identifiers are used in the generated optional import file.
