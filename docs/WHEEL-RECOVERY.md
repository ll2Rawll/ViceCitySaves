# Wheel recovery — v0.6.1

An Xbox Series player reported that calling a vehicle fitted with monster-truck
rims and tyres crashed the game. The receiving model, exact donor and affected
save were not provided. The engine-level cause has **not** been reproduced or
identified. This update prevents a suspect edit and provides a targeted recovery;
it does not make monster wheels universally compatible with supercars.

The earlier implementation transplanted part words. Its 3D preview separately
repositioned the geometry and lifted the displayed body. Those preview operations
do not write matching collision, suspension or handling data. Passing a checksum
and loading the preview did not establish in-game compatibility.

## What changed

- Six Marshall rim/tyre mesh identifiers are held back on receiving models whose
  own wheel catalogue does not list them. Parts native to a model remain allowed.
- Merge Cars, legacy swaps, regular/forced mod edits, and the final garage-write
  check reject new unsupported transplants. Existing affected saves can still
  open. Nothing is silently changed on import.
- Garage detects affected car records and old pending/saved wheel drafts. Its
  **Restore this car’s wheels** button stages the receiving model’s own wheel
  recipe, retaining unrelated parts and edits. **Save edits** writes the copy.
- Recovery is offline. It uses wheel-slot ownership extracted from the previously
  inspected public manifest and the existing complete donor record for the
  receiving model. An unknown or ambiguous recipe is refused; it never removes
  the whole vehicle or guesses replacement hashes.
- The original input file is preserved. The existing backup/export workflows
  remain in place.

The held-back identifiers are `08eee0a0`, `1979189d`, `1ad78475`, `66a19d20`,
`8a20641d` (rims), and `d651eac4` (tyres). This is a precautionary group based on
the feature implicated by the report; these six parts have not each been tested
on the user's Xbox.

## Evidence and validation

`engine/vehiclewheels_data.py` records the source URL and SHA-256 of the manifest
used for the original feature. Regenerate with
`python tools/gen_vehiclewheels.py /path/to/manifest.json`; `--check` verifies it.
The generated data covers wheel ownership for 292 models and contains no meshes.

`tests/test_vicecity_vehicles.py` checks rejection through multiple write routes,
native model exceptions, checksum/read-back integrity, repair of a synthetic
affected record, retention of another donor bumper, unrelated-section preservation,
idempotency, and cleanup of older mixed saved drafts. The wider merge/forced-mod
regressions remain in the Windows release workflow.

`scripts/check_wheel_recovery.py` imports an affected synthetic save through the
real UI with 3D assets disabled, checks desktop and phone layouts, stages recovery,
saves, reloads and exports. It verifies native wheel words, preservation of the
original file and byte-identical unrelated sections.

These are editor and save-format checks. The affected physical Xbox save and
in-game delivery still need confirmation. If recovery is unavailable or the
vehicle still crashes, restore a save from before the wheel swap and retain the
affected copy for diagnosis.

Upstream research reviewed:
[expcodes’ Merge Cars documentation](https://github.com/expcodes/save-garage/blob/2740dc02304e77296f329c8640db0dd16d676741/MY-MODS.md).
It reports limited PS5 fitment tests with discrepancies from the preview; it does
not establish a universal monster-wheel conversion or a verified fix for this
Xbox crash. The earlier [vehicle research](VICECITYSAVES-VEHICLE-RESEARCH.md)
remains available as historical evidence.
