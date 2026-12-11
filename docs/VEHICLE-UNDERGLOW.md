# Purple underglow

The app has an Experimental purple underglow checkbox for all 30 models in the
**Bikes** class and all eight **Military** models. It is available in pending
vehicle cards, **Your garages → Change this car**, and **Mod shop**. The control
does not need the online 3D assets. Enabling/disabling it stages an edit for the
normal review, save and export flow.

## Data and scope

`engine/vehicleunderglow.py` holds the three verified part/item pairs from the
Tempesta save. The [donor analysis](TEMPESTA-COSMETICS.md) explains their provenance.
Part names use `cmn_lightmod_neonlights_{front|back|side}_purple`; shop item names
prefix that with `vehiclemod_`. Recipient slots use
`slotid_vmod_<recipient>_base_lightmod_neonlight_{front|back|side}`.

Both the record part words and their three inventory child rows are written.
Child rows have quantity 1, are not equipped, and belong directly to the vehicle.
Record length, word count and CRC are rebuilt through the existing writer.

- New ordinary bikes and military builds can opt in, including the Armed +
  road-car delivery path. No generic `mods` override is needed on Armed builds.
- Already parked bikes and military vehicles can add or remove the purple parts,
  including imported BMX builds and military vehicles with a road-car item alias.
- Existing vehicles need an indoor garage spot and a valid, uniquely referenced
  record. Unknown or conflicting lighting rows are locked instead of overwritten.
- New edition/configuration/Standout presets use their original add path. After
  they are saved in a normal garage, use the parked vehicle checkbox if editable.
- Other colors, Cyberlines, wheels, handling, protection flags and weapon changes
  are outside this option. No 3D glow is fabricated.

The dedicated existing-vehicle capability leaves ordinary mod, plate and portable
export restrictions intact. It validates the real record model before deriving
attachment slots. Only the native inventory item or an existing supported
military delivery alias is accepted; the inventory vehicle row is never replaced.

## Request shape

New vehicle (alongside normal add fields):

```json
{"experimental": true, "add": [{"model": "43779c54", "purpleUnderglow": true}]}
```

Existing vehicle, using its record key returned by the garage reader:

```json
{"experimental": true, "underglow": [{"key": "<record key>", "purple": true}]}
```

Use `false` to remove the known purple parts and rows. Requests are idempotent.
Unrecognized colors/duplicate rows are not replaced. Existing-vehicle targets
are restored only for the same save, not copied by record key into unrelated saves.

## Validation

`tests/test_vehicle_underglow.py` exercises all 38 native adds, every military
delivery alias with its available Armed build, editing and removal, exact part
and item hashes, model-specific slots, CRCs, byte-identical vehicle-record
restoration, unchanged unrelated save sections, idempotence, and invalid requests.
Inventory JSON whitespace can change on a round trip; its decoded values must
return exactly to their original values after lighting is removed.

`tools/check_vehicle_underglow.py` imports a synthetic save into the real app,
edits an existing BMX, adds a Sanchez and an Armed APC, tests the Experimental
gate and undo, checks four viewport widths, saves/reloads/exports, reads the
result with the Python engine, then removes lighting from the aliased APC and
exports again. It runs with 3D assets unavailable and leaves the input untouched.

These checks establish save serialization, not visible lighting or long-term
in-game persistence. The app labels the option Experimental accordingly.
