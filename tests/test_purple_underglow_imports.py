"""Serialization checks for the Tempesta-derived experimental purple imports."""
from pathlib import Path
import importlib.util
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import pytest
import featurelib as fl
import garage as g
import vehicleshare as vs
from test_vicecity_vehicles import empty_garage, free_spot, raw_record

spec = importlib.util.spec_from_file_location('purple_generator', ROOT / 'tools/cosmetics/generate.py')
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


@pytest.fixture(scope='module')
def pairs():
    return gen.builds()


def test_tempesta_slots_match_observed_save_values():
    assert [f'{g.J("slotid_vmod_tempesta_base_lightmod_neonlight_" + d):08x}'
            for d, _, _ in gen.PURPLE] == ['48c6e648', 'a10143a9', 'bea5b5ba']
    assert [(f'{word:08x}', f'{item:08x}') for _, word, item in gen.PURPLE] == [
        ('3526364f', '42b7407e'), ('2ec0e71f', '85845214'), ('924557af', 'db27eec9')]


def test_only_three_words_and_matching_rows_added(pairs):
    assert len(pairs) == 34
    for original, variant in pairs:
        assert variant['words'] == original['words'] + [f'{w:08x}' for _, w, _ in gen.PURPLE]
        assert variant['rows'][:len(original['rows'])] == original['rows']
        name = g.MODELS[int(original['model'], 16)]['name']
        assert variant['rows'][len(original['rows']):] == [
            [f'{item:08x}', f'{g.J("slotid_vmod_" + name + "_base_lightmod_neonlight_" + d):08x}', False, 1]
            for d, _, item in gen.PURPLE]
        assert {k: variant[k] for k in ('model', 'preset', 'plate', 'name')} == {
            k: original[k] for k in ('model', 'preset', 'plate', 'name')}
        with pytest.raises(ValueError, match='already contains'):
            gen.with_purple({k: variant[k] for k in vs.CAR_KEYS})


def test_every_import_roundtrips_without_changing_other_sections(pairs):
    for original, variant in pairs:
        clean = {k: variant[k] for k in vs.CAR_KEYS}
        assert vs.decode(vs.encode(clean)) == clean
        before = empty_garage()
        choice = {'experimental': True, 'shared': [{'car': clean, 'spot': free_spot(before)}]}
        after, log = g.apply(before, choice)
        car, = g.read(after)['vehicles']
        assert vs.export(after, car['key'])['car'] == clean
        assert g.apply(after, choice) == (after, [])
        raw = raw_record(after, car['key'])
        assert g.record_set_words(raw, list(g.record_words(raw)))[0] == raw
        base, _ = g.apply(before, {'experimental': True, 'shared': [
            {'car': original, 'spot': free_spot(before)}]})
        a, b = fl.Save(base), fl.Save(after)
        assert all(x == y for e, x, y in zip(a.ents, a.secs, b.secs)
                   if e[0] not in {g.SEC_INV, g.SEC_VEH})
        assert log


def test_file_has_only_portable_fields_and_all_34_builds(pairs):
    file = ROOT / 'extras/purple-underglow.sgvehicle.json'
    assert file.read_text() == vs.build_file([v for _, v in pairs]) + '\n'
    parsed = vs.parse_file(file.read_text())
    assert len(parsed) == 34
    assert all(set(car) <= vs.FILE_CAR_KEYS for car in parsed)
    assert sum(car['model'] == '43779c54' for car in parsed) == 6
    assert sum(car['model'] in gen.MILITARY for car in parsed) == 8
