# Tempesta purple underglow and Cyberlines investigation

11 December 2026. This is save-format research, not a console compatibility claim.

## Result

The corrected `idk.zip` contains the requested **SARC0002** in
`0003/atoms/0000.bin`. The matching autosave is **SARC0015**, in
`0004/atoms/0000.bin`. Their Tempestas have identical part lists and bought-mod
rows. Both have all three purple underglow components and **Cyberlines 7**.

Purple underglow's part, item and inventory-slot mappings are established.
Cyberlines 7's pattern part is identified, but its complete purchase/color recipe
is **not** isolated. Nothing labels the other ordinary livery entry “Cyberlines”.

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

## Cyberlines: identified pattern, incomplete transfer recipe

The new Tempesta contains `2f5d8514`, named **Cyberlines 7** by the upstream
catalogue extraction, in part group `46268fee`. It is absent from the old car.
The same catalogue lists this exact part for the Tempesta only. Its Vitello
Cyberlines 7 is a different part, `e8120e88`. Neither part is listed for the BMX
or the eight military models. The 3D/option catalogue therefore does not prove
cross-model rendering or texture alignment.

There is also an ordinary shared livery part `3283b29c`, item `6d4e4e82`, at
Tempesta slot `302c2bcd` (`slotid_vmod_tempesta_base_livery`). Its name and
relationship to the customizable pattern are unproven. It must **not** be
relabeled Cyberlines or copied as though it were the whole Cyberlines recipe.

The old/new comparison changes **103 part values in and 78 out**, plus 32 new
child rows. Wheels, tires, performance, interior parts, bodywork and paint all
changed too. Copying that entire difference would import unrelated changes.
The purchase row for the customizable pattern and any associated color/finish
parts have not been uniquely linked to it. No Cyberlines import is supplied.

**One controlled comparison would resolve the next step:** from the currently
supplied Tempesta, remove only Cyberlines, leave purple underglow and every other
modification alone, then save the same car again. Record which shop option was
selected. The current uploaded save is the “with Cyberlines” sample, so it does
not need to be sent again. Comparing that pair can isolate which part and row
changes belong to the pattern instead of paint or unrelated upgrades.

## Optional purple transfer file

[`extras/purple-underglow.sgvehicle.json`](../extras/purple-underglow.sgvehicle.json)
contains 34 optional experimental variants:

- the existing 20 car builds;
- the existing six BMX builds;
- eight native military base builds, for save-format experiments.

Use **Garage → Import a shared car** and select this file. Select an individual
build and a free spot. These are **new vehicles**, not edits to an existing
vehicle or its trunk contents. Only three purple part words and their three
matching item rows were added to each source build. The car/BMX builds retain
their existing wheels, upgrades and designs. Cyberlines is not included.

**Military limitation:** portable vehicle files do not preserve the military
panel's road-car delivery alias or its separate Armed request. These eight
variants are native base-model records, not replacements for the panel's armed
delivery builds. Serialization success does not establish that the game will
deliver them, fire their weapons or render neon lights on their geometry.
Aliased military export was explicitly refused by the existing `read_only`
guard; that guard has not been bypassed.

The tests exercise all 34 native variants through the existing writer: file and
share-code parsing, import into a synthetic garage, exact export/read-back,
record CRC, repeat application as a no-op, and preservation of sections outside
Inventory and Vehicles. They do **not** run GTA VI. A cold game load and another
in-game save are still needed to determine rendering and persistence on each
target model. There is no invented glow effect in the 3D preview.

Reproduce:

```
.venv/bin/python tools/cosmetics/generate.py --check
.venv/bin/python -m pytest -q tests/test_purple_underglow_imports.py
```

## Public evidence used alongside the user's save

- [Save Garage studio catalogue](https://github.com/NotHGM/save-garage/blob/381f458fe8096cbaddc3eef4947fb0f0f3eeedd1/ui/studio/studio-cars.json):
  Cyberlines pattern names and model-specific option groups. SHA-256:
  `8c70d8d0d2f1dceca02a28ee5739798a02768d1fbfc2a72f15060edaf3cdea10`.
- [Its generator](https://github.com/NotHGM/save-garage/blob/381f458fe8096cbaddc3eef4947fb0f0f3eeedd1/tools/gen_studiocars.py):
  explains the option and name relationships to the extracted game catalogue.
- [English text tables](https://github.com/psviethoa/gta6-text-lang/blob/932ac7cd076d67017eab4272c4fa7429243da638/en-US.tsv):
  underglow slot labels and Cyberlines labels. SHA-256:
  `4df9364d92aa2e985c2a0ff3a209f8a2854d62120246441fd6faeb958e93803c`.
- [ViceHook research](https://github.com/0x000NULL/vicehook/blob/61ea9b70f4b6ed92b6d3639b09e44f038740b887/docs/MONEY-LOOKS-MOVEMENT.md):
  corroborates separate front/back/side light recipes. Its runtime-native notes
  are not treated as saved fields or evidence of purple cross-model support.

The extra downloaded catalogues and original saves remain outside version
control. Only the existing project's portable preset data and the newly
verified part/item identifiers are used in the generated optional import file.
