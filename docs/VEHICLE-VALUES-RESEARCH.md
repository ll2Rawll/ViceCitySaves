# Vehicle speed and damage values

Research date: 10 December 2026. Applies to the source branch `feature/curated-street-builds`.

## What the deeper investigation found

There is a concrete durability lead: the published `xboxsx-930` schema describes a saved-vehicle structure with five damage-protection booleans and a tyre-puncture boolean. It belongs to **CSaveGarages**, a different structure from the inventory-backed vehicles edited by this project's garage writer. No verified connection between those booleans and the collection's parked vehicles has been found. No new speed, health or protection value is written by this change.

The 20 builds already use the highest named engine stage where its family is mapped (16 builds), transmission level 3, and appropriate boost parts. Their exact choices and limitations are in the [collection audit](STREET-BUILDS-AUDIT.md). Higher numeric handling values cannot currently be supplied through a verified save field. “Highest named stage” does not establish the fastest possible in-game setup.

## Candidate saved protection fields

Pinned source: [ragetools/vi-natives, b930.json](https://github.com/ragetools/vi-natives/blob/a8b349159fd28da7a86da203204b39dc5d92173c/structs/b930.json), build label `xboxsx-930`, 19,656 structures. The following are declared `bool` in `CSaveGarages__CSavedVehicle` (`0x977F7171`):

| Field | JSON key if serialized by the hashed-key writer | Possible purpose suggested by the name |
|---|---|---|
| `bNotDamagedByBullets` | `$0x8e3df16a` | Bullet protection |
| `bNotDamagedByFlames` | `$0x2e725673` | Fire protection |
| `bIgnoresExplosions` | `$0x7638481c` | Explosion protection |
| `bNotDamagedByCollisions` | `$0x57d4ed88` | Collision protection |
| `bNotDamagedByMelee` | `$0x8f7a9ad0` | Melee protection |
| `bTyresDontBurst` | `$0x23d3a43f` | Puncture-resistant tyres |

The schema's parent chain is:

```text
CSaveGarages (0x42258530)
  SafeHouses (0x58DAF7C3)
    CSaveGarages__CSavedVehiclesInSafeHouse (0x414F1E54)
      VehiclesSavedInThisSafeHouse (0x26533C8A)
        CSaveGarages__CSavedVehicle (0x977F7171)
```

The editor and published save-section dictionary name section `72194fcc` **Garages**. The inspector checks this candidate parent chain inside that section. This is a schema-based search, not confirmation that the game uses this chain for ordinary owned cars. Empty or unused structures may exist; a present `true` value would still require checking the target vehicle, the load path and cold-load behavior. Even all six flags would not establish immunity to every destruction mechanism.

Evidence against assuming this is already supported:

- The current editor's vehicles live in `Vehicles` (`7e56d644`) and `Inventory` (`d3f59a5e`). Their packed records use a different format and identity system.
- **All 56 bundled donors** have a mod-word list followed only by the tag-7, eight-byte plate field. Those words identify parts; they are not floating-point speed or health values. Other observed street-record tags remain insufficiently decoded and must be preserved.
- **None of the 23 child fields** of `CSaveGarages__CSavedVehicle` occurs in the pinned published dictionary of **843 observed JSON keys**. `SafeHouses` and `SavedGarages` do occur. This is a limited corpus, not proof that no save can contain the child fields.
- No player save was available for this investigation. All new checker tests use synthetic containers, including the 20 builds imported through the real writer.

**Schema memory offsets are not JSAV file offsets or packed vehicle-record offsets.** In particular, writing bytes 39–44 in a normal garage record would not set these booleans. The same schema's `AudioEngineHealth` and `AudioBodyHealth` are signed shorts with unverified gameplay semantics; setting them to 32767 is not an established invincibility technique.

## Speed and handling values

The same metadata describes `CVehicleModStat` (`0x0E84E473`) with a numeric `modifier`, a mod `type`, `audioApply` and `weight`. Those are game-data definitions. A saved upgrade word selects a predefined part; changing the word's number does not change that part's modifier. Duplicating turbo words, inventing a stage-5 hash or combining several engine families has no verified performance benefit.

`VehicleDamageHandlingData` (`0x7475B8EA`) declares these floats:

| Handling field | Hash |
|---|---|
| `fCollisionDamageMult` | `453939b1` |
| `fWeaponDamageMult` | `58604d22` |
| `fDeformationDamageMult` | `884436a3` |
| `fEngineDamageMult` | `56f69b37` |
| `fWeaponDamageScaledToVehHealthMult` | `3f4bacd4` |

They are a useful lead for game-data or runtime research. No path from this editor's serialized vehicle records to overrides of these values has been established. No handling multiplier is written, and no effect of zero, negative or extreme values is claimed. Another unnamed handling subtype contains `fMaxSpeed`; its vehicle class and semantics are unresolved, so it is not treated as a per-car speed slider.

The stock `DefaultBodyHealth = 1000` values in the collection are catalogue references. Editing those Python metadata values would change a displayed reference, not the game's vehicle definition. Wear-state items such as `RestoreEngine` and `RestoreTires` are also separate from persistent protection. Inventory `RepairCosts` and ownership/tracker bits are not supported substitutes for health or proof flags.

The [existing protection research](VICECITYSAVES-GODMODE-RESEARCH.md) identifies runtime functions such as `SET_ENTITY_PROOFS`. Their availability does not establish a save-based way to call them or preserve their effects.

## Read-only save checker

Run against a **decrypted JSAV** file with the project's Python environment:

```sh
.venv/bin/python scripts/audit_vehicle_values.py /path/to/decrypted-save.bin
```

The command prints JSON to stdout. It does not edit, rebuild or export the input. It reports:

- Whether the candidate Garages section/parent chain is present, absent or unrecognized.
- Candidate entries by array index and optional model hash; the six fields as present booleans, missing or invalid-type. Missing is never interpreted as false. The `bUsed` field is reported separately.
- The current Vehicles section's record count, recognized garage/street layouts and trailing tag/length/flag patterns. Unknown layouts remain unknown.

It omits plates, coordinates, account identifiers and raw record bytes. It does not search arbitrary nested objects, reinterpret typed-array wrappers or invent missing fields. Duplicate JSON keys/sections are reported as unrecognized. The report always states that gameplay and the protection mapping are unverified.

A useful next sample is a decrypted save that contains candidate entries, together with its exact game/platform version and which parked car the entry represents. Controlled before/after saves around repair or damage can also help identify the ordinary record's unknown fields. Finding an entry would justify tracing its loader and testing one reversible change in a disposable copy, followed by a full cold load and separate bullet, flame, collision, explosion and tyre tests. It would not justify blanket writes to unrelated records.

## Sources and reproducibility

| Input | Pinned revision | SHA-256 |
|---|---|---|
| `ragetools/vi-natives/structs/b930.json` | `a8b349159fd28da7a86da203204b39dc5d92173c` | `2a115f2f75e7b0fd64505ede0295a8a8ff74c7bfa99e1e6e5490bc77bdf6ffd0` |
| [NotHGM/gta6-hash-database/data/save/json_keys.tsv](https://github.com/NotHGM/gta6-hash-database/blob/66a512b7943ac226c3d1a6764b65f2f2eeac1410/data/save/json_keys.tsv) | `66a512b7943ac226c3d1a6764b65f2f2eeac1410` | `bce47299aeb2c68af9804e4a4ae91d5d0334b5de2570edada17e2de65827ebaa` |
| [NotHGM/gta6-hash-database/data/save/items.tsv](https://github.com/NotHGM/gta6-hash-database/blob/66a512b7943ac226c3d1a6764b65f2f2eeac1410/data/save/items.tsv) | `66a512b7943ac226c3d1a6764b65f2f2eeac1410` | `51e55c3e38b205810b7775a4c17662b10a11bfc5f97afb152a60528c67d887d1` |

The 16 community hash files at the same hash-database revision were also inspected for handling, stat-mod and wear-state names. A case-insensitive literal search across 413,171 C/C++/header/Markdown files in [q8j-dev/gta-6-decompile](https://github.com/q8j-dev/gta-6-decompile/tree/63a8050170fcc8ce56dbbf81d8b141711d4eca4a) found no matches for `CSaveGarages`, the candidate structure/proof hashes, the two sampled damage-multiplier names, `fInitialDriveForce`, `CVehicleModStat`, `cmn_statmod` or `cmn_wearstate`. This is weak negative evidence: reconstructed code has anonymous names and different formatting/build coverage. It is not a complete data-flow analysis and does not show that the structures are unused.

To repeat the key schema/corpus comparison after downloading the pinned files into a separate research directory:

```python
import csv, json
from pathlib import Path
schema = json.loads(Path('b930.json').read_bytes())
keys = {r['hash'].lower() for r in csv.DictReader(Path('json_keys.tsv').open(), delimiter='\t')}
saved = schema['structs']['0x977F7171']
print(schema['build'], len(schema['structs']), len(keys))
print([(f['name'], f['type'], f['hash']) for f in saved['fields']])
print([f['name'] for f in saved['fields'] if f['hash'][2:].lower() in keys])
# xboxsx-930, 19656, 843; final list: []
```

Targeted validation:

```sh
.venv/bin/python -m pytest tests/test_vehicle_values_audit.py tests/test_streetbuilds.py -q
```

Result: **82 passed** (39 new inspector checks and 43 existing collection checks). Python compilation and `git diff --check` also passed. These tests establish scoped detection, boolean typing, malformed-container handling, omission of unrelated/private fields, input preservation, and compatibility with all 20 imported builds. They do not establish physical-console behavior. No game files, player saves, production API behavior or collection values were changed in this research follow-up.
