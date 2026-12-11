# Fill all gas tanks

Open **Garage → Your garages → Fill all gas tanks**, then review and save edits.
The button stages one bulk action and changes to **Undo refill**. It participates
in saved-session restoration, copying edits to another save, normal export and
feature search. Existing vehicle cards show the saved fuel percentage when known.

The action fills compatible owned records, including personal/storage vehicles
listed outside a garage and vehicles added or replaced in the same edit. Existing
full records are unchanged. Bicycles and trailers, missing records, ambiguous
references, bad checksums and unknown fuel layouts are skipped. The control shows
ready/full/skipped totals for the loaded save; additions are evaluated when saved.
The game ignores this field on vehicles without a petrol component. This is not
an electric-battery editor or infinite-fuel switch.

## Evidence for the field

This is not inferred from a `fueltank` part name. That part can describe tank
condition. The fuel quantity is the first little-endian float of vehicle-record
**TLV tag 5**. The following independently trace the serialized value to the tanks
in the public engine analysis pinned to
[`63a8050170fcc8ce56dbbf81d8b141711d4eca4a`](https://github.com/q8j-dev/gta-6-decompile/tree/63a8050170fcc8ce56dbbf81d8b141711d4eca4a):

1. [`sub_1424ef7b0`](https://github.com/q8j-dev/gta-6-decompile/blob/63a8050170fcc8ce56dbbf81d8b141711d4eca4a/src/americas/src/sub_story/game/vfx/vfx_1424e9b50.cpp#L3462)
   switches on `tag + 1`. Tag 5 calls `sub_1424f0190`, copies the payload's first
   four bytes into state offset `0xb0`, and enables state bit `0x10`.
2. In that same file, `sub_1424f11b0` is the inverse writer: tag 5, version 1,
   first payload word from state offset `0xb0`, followed by two collections.
   An empty collection pair gives the observed 12-byte minimal payload.
   The reader also supports version 0, containing only the four-byte fraction.
3. [`sub_1457dfe60` / `sub_1457e0230`](https://github.com/q8j-dev/gta-6-decompile/blob/63a8050170fcc8ce56dbbf81d8b141711d4eca4a/src/americas/src/sub_story/game/animation/animation_1457dfe60.c#L163)
   use state bit `0x10` to restore the structure at `+176` (`0xb0`). Its first
   float is passed to `sub_145929ce0` for the vehicle's petrol component. The load
   path floors the fraction at 0.05, which does not affect a full refill.
4. [`sub_145929ce0`](https://github.com/q8j-dev/gta-6-decompile/blob/63a8050170fcc8ce56dbbf81d8b141711d4eca4a/src/americas/src/sub_story/game/audio/audio_145929c50.c)
   sets each tank's level to **fraction × tank capacity**, through a clamping
   setter. It is also used by the native
   [`_SET_PETROL_LEVEL_FRACTION`](https://github.com/ragetools/vi-natives/blob/a8b349159fd28da7a86da203204b39dc5d92173c/natives/VEHICLE/_SetPetrolLevelFraction.md)
   (`0x27AF2B2CB362AC7B`). **1.0 is full**, not 100.0 or a guessed capacity.
5. [`sub_141a36ce0`](https://github.com/q8j-dev/gta-6-decompile/blob/63a8050170fcc8ce56dbbf81d8b141711d4eca4a/src/americas/src/sub_story/game/network/network_141a36c70.c)
   initializes this state with fraction 1.0 and empty collections.

These are decompiler-derived semantics, not a claim that the app was tested in a
running game. No source archive, private save or format key is shipped here.

## Write boundaries

`engine/vehiclefuel.py` checks the existing record CRC, header, word list, unique
inventory reference, model and TLV boundaries. Supported tag-5 layouts are
version 0 / 4 bytes and version 1 / 12, 60, 64 or 68 bytes. Existing fractions
must be finite and between zero and one. Duplicate tags and unknown layouts are
not rewritten.

For an existing fuel block, exactly its first four bytes become `00 00 80 3f`;
all remaining payload bytes stay intact. For a native plate-only garage record,
the writer inserts tag 5 / version 1 / 12 bytes containing 1.0 and two zero
collection counts, before the plate. It updates the total length and CRC.
It never inserts a fuel block into an unfamiliar partial scene record.

A plate plus only this minimal fuel state retains ordinary plate, upgrade and
mod capabilities. It is not relabeled as console-tested. Records containing
additional state retain their existing restrictions. Adding fuel does not change
parts, plate text, vehicle model/spec, delivery aliases, weapons, inventory rows,
trunk contents, damage, handling or any other save section.

Refilling runs after ordinary garage operations, so newly added vehicles are
included and removed ones are not revisited. Reapplying it is a no-op. The writer
reopens the output and compares complete record objects against the expected
result, and checks unrelated sections. The autosave size guard still applies.

Request:

```json
{"refuelAll": true}
```

## Validation and remaining limit

- `tests/test_vehicle_fuel.py`: exact byte preservation for supported payloads,
  full/empty/partial fuel, minimal insertion, subsequent plate and upgrade
  capability, military aliases/Armed builds/underglow, malformed and shared
  records, bicycle skips, removals, additions and idempotence.
- `tools/check_vehicle_fuel.py`: real app import, stage, undo, review, four
  viewport widths, add a motorcycle after selecting refill, save, reload,
  export, reopen and already-full state. The bicycle stays untouched and the
  source file is unchanged.
- Read-only source-save check: the supplied Tempesta's stored fraction was
  approximately 67.12%; an in-memory edited copy reads 100%. Its other bytes,
  including all cosmetic parts, were preserved. The original was not modified.

Save serialization and the engine field mapping have been checked. The visible
fuel gauge and persistence after driving/resaving still need an in-game check.
