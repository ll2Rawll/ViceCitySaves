"""Minimal pattern experiments; these do not test rendering in GTA VI."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import pytest
import garage as g
import featurelib as fl
import vehicleshare as vs
from test_purple_underglow_imports import gen
from test_vicecity_vehicles import empty_garage, free_spot, raw_record


@pytest.fixture(scope='module')
def sources():
    return gen.builds()


def test_native_pattern_mapping_is_model_specific():
    assert gen.PATTERN_DATA['slot'] == '46268fee'
    assert gen.PATTERN_DATA['nativeCyberlines7'] == {
        '1044926f': '2f5d8514', '78529595': 'e8120e88'}
    for model, part in gen.PATTERN_DATA['nativeCyberlines7'].items():
        values = gen.PATTERN_DATA['patterns'][model]
        assert part in {values[i:i + 8] for i in range(0, len(values), 8)}


@pytest.mark.parametrize('purple', [False, True])
def test_minimal_change_file_and_exact_save_roundtrip(sources, purple):
    pairs = gen.pattern_builds(sources, purple=purple)
    name = 'cyberlines7-purple' if purple else 'cyberlines7-pattern'
    file = ROOT / 'extras' / (name + '.sgvehicle.json')
    assert file.read_text() == vs.build_file([variant for _, variant in pairs]) + '\n'
    assert len(vs.parse_file(file.read_text())) == len(pairs) == 34
    for original, variant in pairs:
        clean = {key: variant[key] for key in vs.CAR_KEYS}
        expected = gen.PATTERN_DATA['nativeCyberlines7'].get(original['model'], '2f5d8514')
        assert [w for w in clean['words'] if w in gen.PATTERNS] == [expected]
        baseline = gen.with_purple(original) if purple else original
        assert clean['rows'] == baseline['rows']  # no guessed pattern purchase entry
        assert [w for w in clean['words'] if w not in gen.PATTERNS] == [
            w for w in baseline['words'] if w not in gen.PATTERNS]
        assert {k: clean[k] for k in ('model', 'preset', 'plate', 'name')} == {
            k: original[k] for k in ('model', 'preset', 'plate', 'name')}
        assert gen.with_cyberlines(clean) == clean
        assert vs.decode(vs.encode(clean)) == clean
        before = empty_garage()
        choice = {'experimental': True, 'shared': [{'car': clean, 'spot': free_spot(before)}]}
        after, _ = g.apply(before, choice)
        car, = g.read(after)['vehicles']
        assert vs.export(after, car['key'])['car'] == clean
        assert g.apply(after, choice) == (after, [])
        raw = raw_record(after, car['key'])
        assert g.record_set_words(raw, list(g.record_words(raw)))[0] == raw
        unmodified, _ = g.apply(before, {'experimental': True, 'shared': [
            {'car': original, 'spot': free_spot(before)}]})
        a, b = fl.Save(unmodified), fl.Save(after)
        assert all(x == y for e, x, y in zip(a.ents, a.secs, b.secs)
                   if e[0] not in {g.SEC_INV, g.SEC_VEH})


def test_stacked_source_patterns_are_not_silently_stripped(sources):
    original = next(c for c, _ in sources if c['model'] == '1044926f')
    car = dict(original, words=[w for w in original['words'] if w not in gen.PATTERNS]
               + ['2f5d8514', 'e8120e88'])
    with pytest.raises(ValueError, match='multiple customizable patterns'):
        gen.with_cyberlines(car)
