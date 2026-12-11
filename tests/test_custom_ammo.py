"""Custom saved ammo counts, never a claim that the game accepts above-cap ammo."""
import json

import pytest

import synth
import app
import copyedits
import money as M
import savedit
from test_stash_bank_ammo import ammo_save
from test_platforms import money_jsav
from test_xboxsave import jsav_like


def fixture():
    """Synthetic, importable story save with both characters and unrelated sections."""
    sections = synth.sections(money_jsav())
    sections[M.SEC_INV] = synth.sections(ammo_save(
        {savedit.AMMO_HASH['pistol']: 12, savedit.AMMO_HASH['rifle']: 45},
        {savedit.AMMO_HASH['pistol']: 23, savedit.AMMO_HASH['sniper']: 7,
         savedit.AMMO_HASH['launched_rpg']: 2}))[M.SEC_INV]
    return jsav_like([(h, b) for h, b in sections.items() if h != M.SEC_LEDGER],
                     [(M.SEC_LEDGER, sections[M.SEC_LEDGER])])


def rows(b):
    return savedit.ammo(savedit.section(b, M.SEC_INV))


def change(b, inv=0, kind='pistol', count=4321, **extra):
    a = next(a for a in rows(b) if a['inv'] == inv and a['type'] == kind)
    return {k: a[k] for k in ('inv', 'idx', 'value')} | {'newValue': count} | extra


def assert_only_counts(before, after, changes):
    old, new = synth.sections(before), synth.sections(after)
    expected = json.loads(old.pop(M.SEC_INV))
    for ch in changes:
        expected['$0x7a47cb05']['$0xd3f59a5e']['$0x789bdd41'][ch['inv']][M.K_MAIN][M.K_QTY]['$data'][ch['idx']] = ch['newValue']
    assert json.loads(new.pop(M.SEC_INV)) == expected
    assert old == new


def test_read_exposes_separate_normal_and_custom_limits():
    a = rows(fixture())
    assert (a[0]['full'], a[0]['max'], a[0]['customMax']) == (100, 100, 9999)
    assert (a[-1]['full'], a[-1]['max'], a[-1]['customMax']) == (None, 9999, 9999)


@pytest.mark.parametrize('inv,count', [(0, 101), (1, 9999), (0, 4321.0), (1, 1)])
def test_custom_roundtrip_changes_only_requested_quantity(inv, count):
    b = fixture()
    ch = change(b, inv=inv, count=count, custom=True)
    out, log = savedit.apply(b, {'ammo': [ch]})
    assert_only_counts(b, out, [ch])
    assert next(a for a in rows(out) if a['inv'] == inv and a['type'] == 'pistol')['value'] == count
    assert log[0].get('custom', False) == (count > 100)
    assert log[0].get('experimental', False) == (count > 100)
    if count > 100:
        assert 'custom amount (experimental)' in app.summarize(log)[0]['label']


@pytest.mark.parametrize('extra', [{}, {'custom': False}])
def test_normal_edit_keeps_normal_cap(extra):
    b = fixture()
    with pytest.raises(M.SaveError, match='out_of_range'):
        savedit.apply(b, {'ammo': [change(b, count=101, **extra)]})
    ch = change(b, count=100, **extra)
    out, _ = savedit.apply(b, {'ammo': [ch]})
    assert_only_counts(b, out, [ch])


@pytest.mark.parametrize('value', [0, -1, 10000, 2**63, 1.5, True, '5000', None, float('inf'), float('nan')])
def test_custom_count_rejects_invalid_values(value):
    b = fixture()
    with pytest.raises(M.SaveError, match='bad_value|out_of_range'):
        savedit.apply(b, {'ammo': [change(b, count=value, custom=True)]})


@pytest.mark.parametrize('flag', [1, 0, 'true', 'false', None, [], {}])
def test_custom_permission_must_be_boolean(flag):
    b = fixture()
    with pytest.raises(M.SaveError, match='bad_value'):
        savedit.apply(b, {'ammo': [change(b, count=50, custom=flag)]})


def test_custom_stale_row_and_non_ammo_row_are_refused():
    b = fixture()
    ch = change(b, custom=True)
    for invalid in (ch | {'value': 13}, ch | {'idx': 0}, ch | {'inv': 2}):
        with pytest.raises(M.SaveError, match='stale_item'):
            savedit.apply(b, {'ammo': [invalid]})


def test_lowering_existing_custom_count_and_normal_full():
    b, _ = savedit.apply(fixture(), {'ammo': [change(fixture(), count=9999, custom=True)]})
    ch = change(b, count=5432, custom=True)
    lower, _ = savedit.apply(b, {'ammo': [ch]})
    assert_only_counts(b, lower, [ch])
    full = change(lower, count=100)
    normal, log = savedit.apply(lower, {'ammo': [full]})
    assert_only_counts(lower, normal, [full])
    assert not log[0].get('experimental')


def test_unknown_full_load_keeps_existing_limit_without_custom_flag():
    b = fixture()
    ch = change(b, inv=1, kind='launched_rpg', count=9999)
    out, _ = savedit.apply(b, {'ammo': [ch]})
    assert_only_counts(b, out, [ch])


@pytest.mark.parametrize('kind,full', [('pistol_rubber', 100), ('rifle_rubber', 300), ('sniper_non_lethal', 80)])
def test_custom_counts_also_work_with_157_nonlethal_ammo(kind, full):
    b = ammo_save({savedit.AMMO_HASH[kind]: full}, {})
    a, = rows(b)
    assert (a['full'], a['max'], a['customMax']) == (full, full, 9999)
    ch = change(b, kind=kind, count=5678, custom=True)
    out, _ = savedit.apply(b, {'ammo': [ch]})
    assert_only_counts(b, out, [ch])


def test_copy_custom_by_character_and_type_not_row_number():
    src = fixture()
    dst = ammo_save({savedit.AMMO_HASH['rifle']: 20, savedit.AMMO_HASH['pistol']: 5},
                    {savedit.AMMO_HASH['sniper']: 12, savedit.AMMO_HASH['pistol']: 6})
    requested = [change(src, inv=0, count=5432, custom=True), change(src, inv=1, count=9999, custom=True)]
    copied, skipped = copyedits.translate(src, dst, {'ammo': requested})
    assert not skipped
    assert all(ch['custom'] is True and ch['idx'] == 3 for ch in copied['ammo'])
    out, _ = savedit.apply(dst, copied)
    assert_only_counts(dst, out, copied['ammo'])
    assert [(r['inv'], r['value']) for r in rows(out) if r['type'] == 'pistol'] == [(0, 5432), (1, 9999)]


def test_copy_normal_still_clamps_and_missing_type_is_skipped():
    b = fixture()
    copied, skipped = copyedits.translate(b, b, {'ammo': [change(b)]})
    assert not skipped
    assert copied['ammo'][0]['newValue'] == 100
    dst = ammo_save({}, {})
    copied, skipped = copyedits.translate(b, dst, {'ammo': [change(b, custom=True)]})
    assert copied['ammo'] == []
    assert skipped[0]['why'] == 'not_carried'


@pytest.mark.parametrize('count', [10000, 1.5, True, '5000'])
def test_copy_does_not_silently_clamp_invalid_custom_values(count):
    b = fixture()
    copied, skipped = copyedits.translate(b, b, {'ammo': [change(b, count=count, custom=True)]})
    assert copied['ammo'] == []
    assert skipped[0]['why'] in ('bad_value', 'out_of_range')


def test_custom_counts_survive_combined_inventory_edits():
    from test_edit_order import save, edits
    b = save(stuck=5000)
    e = edits(b, ammo=4567)
    e['ammo'][0]['custom'] = True
    out, _ = savedit.apply(b, e)
    assert rows(out)[0]['value'] == 4567
    assert M.scan(out)['items'][0]['stuck'] == 0
