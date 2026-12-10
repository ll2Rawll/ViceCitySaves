"""Wheel ownership and recovery after a reported Xbox monster-wheel delivery crash.

The report did not identify the receiving model or exact donor. Hold the six
Marshall wheel meshes exposed by our picker on foreign models as a precaution;
do not claim every one was individually reproduced or that a transplant is safe.
"""
from vehiclewheels_data import WHEELS

MARSHALL = 0x49863e9c
MONSTER_PARTS = frozenset(w for words in WHEELS[MARSHALL].values() for w in words)
ALL_PARTS = frozenset(w for slots in WHEELS.values() for words in slots.values() for w in words)
SLOTS = frozenset({'rims', 'rims_front', 'rims_rear', 'tyres', 'tyres_rear'})


def own(model):
    return frozenset(w for words in WHEELS.get(model, {}).values() for w in words)


def blocked(model, words):
    return set(words) & MONSTER_PARTS - own(model)


def defaults(model, donor_words):
    """Use only unambiguous wheel parts from the receiving model's complete donor."""
    slots = WHEELS.get(model, {})
    selected = {slot: set(parts) & set(donor_words) for slot, parts in slots.items()}
    if not any(s.startswith('rims') for s in selected) or not any(s.startswith('tyres') for s in selected):
        return None
    if any(len(parts) != 1 for parts in selected.values()):
        return None
    return [next(iter(parts)) for parts in selected.values()]
