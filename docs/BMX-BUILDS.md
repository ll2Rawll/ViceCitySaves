# Experimental BMX wheel collection

Six BMX presets appear under **Garage → Custom builds → BMX**. Each uses BMX model
`43779c54`, one of its own configuration palettes, and a matched rim/tyre pair from
a two-wheel motorcycle donor. Choose a build, enable Experimental, choose an owned
garage destination, review the trial, then add it to changes and save normally.
Undo removes a staged addition. Existing capacity and explicit-replacement checks apply.

| Build | BMX configuration | Wheel donor | Rim | Tyre |
| --- | --- | --- | --- | --- |
| Dirt Cult | 0, dark | Sanchez | Spoke Off-Road `6e1dfe0f` | Off-road `9fdfdd32` |
| Boardwalk | 4, silver-grey | Sovereign 107 | Open Spoke `9af2cf26` | `d2d6d515` |
| Pink Static | 5, raspberry | Carbon RS | Modern `47d52c2d` | `63f59c43` |
| Pit Viper | 6, deep green | Sanchez | Random Crossed Spoke `c1e02592` | Off-road `9fdfdd32` |
| Blue Hour | 3, blue | Carbon RS | Open Sports `12b3c1eb` | `33bc8b03` |
| Heavy Metal | 2, red | Sovereign 107 | Notched Cross `bea1316d` | `d2d6d515` |

These are **save-structure-tested experiments, not console-tested builds**. The
BMX has a tyre slot in the 3D manifest but no exposed rim or rim-size slot. The
existing portable format can preserve the donor rim words, but this does not prove
that the game replaces its built-in spokes. It may retain them, ignore the donor,
clip, or fail to spawn the modified bike. No in-game fitment, speed, durability,
or handling result is claimed. Frame colors use the BMX's own saved configuration
parts; the viewer's material coloring is approximate.

## Marshall tyres and large rims

The existing `vehiclewheels` guard blocks foreign Marshall wheel transplants after
a reported Xbox delivery crash whose recipient was not identified. This feature
does not bypass that guard, narrow its scope, or bundle blocked Marshall parts.
The six bikes use motorcycle rims and tyres instead.

No arbitrary sizing index, suspension height, speed multiplier, invulnerability
flag, or physics value is added. The physically larger-looking wheels in the fit
studies are the donor's actual meshes, not an invented save-size control. The
catalogue's wheel-size labels are indexes, not verified inch measurements.

## Preview limits and design checks

The first tyre-only prototypes left gaps around the BMX's original small spokes.
The delivered designs use matched donor rim/tyre pairs instead. Each chosen part
has a real mesh in the named donor's manifest entry, and all are the two-corner
`@lf_lr` wheel exports. No four-wheel truck assembly is used.

Both packaged pictures and the live viewer use `garage3d.mergeAssembly` and the
existing Showroom. It replaces the displayed native wheels with donor geometry,
aligns wheel centers and adjusts the displayed bike height. **Those preview
operations are not save edits and do not establish how the game mounts the parts.**
This is stated on the BMX collection, build sheet, import review and live 3D view.
The preview reads the same donor declarations as the generated saved words.

Source: <https://savegarage.dev/assets3d/manifest.json>, SHA-256
`1594edcddcf30d569298857d7c5977c9e744310e5d7a970a376cc018c1a07efa`.
The pinned manifest is the same revision used for the existing car fit studies.
`tools/bmxbuilds/model-evidence.json` records the selected configurations and donor
parts. Rendering validates their presence against that source. Native wheel
ownership is also checked against the app's offline `vehiclewheels_data` table.

## Reproduce

```sh
.venv/bin/python tools/bmxbuilds/generate.py /path/to/manifest.json --check
.venv/bin/python tools/streetbuilds/render.py /path/to/assets --family BMX --fetch
.venv/bin/python -m pytest tests/test_bmxbuilds.py tests/test_streetbuilds.py tests/test_vicecity_vehicles.py -q
# Requires an empty, signed-out local service; uses synthetic data only.
.venv/bin/python tools/check_street_builds.py --family BMX --assets /path/to/assets
```

Generation imports each preset into a synthetic container using the normal
Garage writer, then reads it back and exports the exact portable result. It does
not patch save bytes outside that writer. Engine checks cover CRCs, model/item
identity, exact export, idempotent retries, ordinary ownership/compendium effects,
distinct bikes, explicit replacement, and rejection of injected Marshall parts.
Browser checks cover filtering, offline retry, Experimental gating, responsive
layout, real donor asset loading, selected-build preview, destination trials,
Undo, two additions, save/reload/export, and preservation of the source file.

Before calling these builds game-compatible, test delivery, spawning, riding,
saving in-game and a cold reload on each intended platform/version. Those checks
require the game and have not been performed here.
