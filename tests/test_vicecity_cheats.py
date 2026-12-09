"""Cheat-unlock research checks using synthetic saves, never player data.

These prove file transformations, not that a cheat works in the running game.
Super Jump is deliberately excluded from the 61-entry research selection;
see docs/VICECITYSAVES-CHEAT-RESEARCH.md for conflicting upstream evidence.
"""
import copy
import json

import pytest
import synth
import challenges as C
import cheatdata
import featurelib as fl
import savedit
from test_platforms import money_jsav
from test_xboxsave import jsav_like

SUPER_JUMP = 0x5469bc9c
SUPPORTED = [f'{u:08x}' for _, u, _, _ in cheatdata.CHEATS if u != SUPER_JUMP]
UNRELATED = 0x12345678


def payloads():
    def record(ident):
        return {'$type': '0x11223344', C.K_ID: {'$data': f'0x{ident:08x}'},
                C.K_DONE: False, C.K_PARAM: {'$type': '0x55667788', C.K_SCORE: 7}}

    groups = [{C.K_SETID: {'$data': f'0x{C.CHEAT_SET:08x}'},
               C.K_LIST: [record(t) for _, _, t, _ in cheatdata.CHEATS]},
              {C.K_SETID: {'$data': '0xf5d004cf'}, C.K_LIST: [record(0x624b005d)]},
              {C.K_SETID: {'$data': '0x348d4be2'}, C.K_LIST: [record(0x12340001)]}]
    ids = [u for _, u, _, _ in cheatdata.CHEATS] + [C.MARKER, UNRELATED]
    # 9 -> 11 exercises a token-width change while retaining unrelated state bits.
    states = [9] * 62 + [1, 255]
    return {C.K_SETS: groups, 'storyProgressSentinel': 37}, [
        {C.K_UNLOCK_IDS: {'$content': 'int_array', '$data': ids[:36]},
         C.K_UNLOCK_STATES: {'$content': 'char_array', '$data': states[:36]}},
        {C.K_UNLOCK_IDS: {'$content': 'int_array', '$data': ids[36:]},
         C.K_UNLOCK_STATES: {'$content': 'char_array', '$data': states[36:]}}]


def cheat_jsav(parts=None):
    challenges, unlocks = parts or payloads()
    base = fl.Save(money_jsav())
    code = [(e[0], t) for e, t in zip(base.ents[:-1], base.secs[:-1]) if e[0] != C.SEC]
    code += [(C.SEC, synth.code_section(C.SEC, challenges))]
    code += [(h, synth.code_section(h, p)) for h, p in zip([0x6df5d2cf, 0x7f587594], unlocks)]
    return jsav_like(code, [(base.ents[-1][0], base.secs[-1])])


def test_selecting_61_preserves_super_jump_story_progress_and_other_data():
    original = cheat_jsav()
    out, log = savedit.apply(original, {'completion': {'cheats': {'cheats': SUPPORTED}}})
    result = C.read_cheats(out)
    assert result['problem'] is None
    assert result['unlocked'] == result['done'] == 61
    assert result['storyFlag'] == {'id': 'ca39875f', 'state': 1, 'set': False}
    assert all(c['state'] == 11 and c['trackerDone'] for c in result['cheats'] if c['id'] in SUPPORTED)
    jump = next(c for c in result['cheats'] if c['id'] == '5469bc9c')
    assert jump['state'] == 9 and not jump['trackerDone']
    old, new = fl.Save(original), fl.Save(out)
    for e, before, after in zip(old.ents, old.secs, new.secs):
        if e[0] not in [C.SEC, 0x6df5d2cf, 0x7f587594]:
            assert before == after
    expected = copy.deepcopy(payloads())
    for rec in expected[0][C.K_SETS][0][C.K_LIST]:
        if rec[C.K_ID]['$data'] != '0x0c7d4ae2':
            rec[C.K_DONE] = True
            rec[C.K_PARAM] = {'$type': '0x209f39e2'}
    for part in expected[1]:
        ids = part[C.K_UNLOCK_IDS]['$data']
        states = part[C.K_UNLOCK_STATES]['$data']
        for i, ident in enumerate(ids):
            if f'{ident:08x}' in SUPPORTED:
                states[i] = 11
    assert json.loads(new.text(C.SEC))[fl.CODE][fl.key(C.SEC)] == expected[0]
    for h, part in zip([0x6df5d2cf, 0x7f587594], expected[1]):
        assert json.loads(new.text(h))[fl.CODE][fl.key(h)] == part
    assert len(log) == 61


def test_existing_all_action_changes_62_entries_and_is_idempotent():
    out, log = C.apply_cheats(cheat_jsav(), {'cheats': 'all'})
    result = C.read_cheats(out)
    assert result['unlocked'] == result['done'] == 62
    assert not result['storyFlag']['set']
    assert len(log) == 62
    again, log2 = C.apply_cheats(out, {'cheats': 'all'})
    assert again == out and not log2


def test_early_use_is_a_separate_opt_in():
    original = cheat_jsav()
    out, log = C.apply_cheats(original, {'cheats': [], 'story_flag': True})
    result = C.read_cheats(out)
    assert result['unlocked'] == result['done'] == 0
    assert result['storyFlag']['state'] == 3
    assert [item['what'] for item in log] == ['story_flag']
    old, new = fl.Save(original), fl.Save(out)
    assert old.text(C.SEC) == new.text(C.SEC)
    assert old.text(0x6df5d2cf) == new.text(0x6df5d2cf)
    expected = payloads()[1][1]
    expected[C.K_UNLOCK_STATES]['$data'][-2] = 3
    assert json.loads(new.text(0x7f587594))[fl.CODE][fl.key(0x7f587594)] == expected


def test_trackers_alone_do_not_set_unlock_bits():
    out, _ = C.apply_cheats(cheat_jsav(), {'trackers': 'all'})
    result = C.read_cheats(out)
    assert result['done'] == 62 and result['unlocked'] == 0
    assert not result['storyFlag']['set']


@pytest.mark.parametrize('kind', ['missing_id', 'duplicate_id', 'array_length', 'bad_state',
                                  'missing_tracker', 'duplicate_tracker', 'bad_param'])
def test_unrecognized_save_layout_is_refused(kind):
    challenge, arrays = payloads()
    ids, states = arrays[0][C.K_UNLOCK_IDS]['$data'], arrays[0][C.K_UNLOCK_STATES]['$data']
    records = challenge[C.K_SETS][0][C.K_LIST]
    if kind == 'missing_id':
        ids[0] = 0x87654321
    elif kind == 'duplicate_id':
        ids[1] = ids[0]
    elif kind == 'array_length':
        states.pop()
    elif kind == 'bad_state':
        states[0] = 256
    elif kind == 'missing_tracker':
        records.pop()
    elif kind == 'duplicate_tracker':
        records[1] = copy.deepcopy(records[0])
    else:
        records[0][C.K_PARAM] = []
    original = cheat_jsav((challenge, arrays))
    assert C.read_cheats(original)['problem'] == 'cheats_layout'
    with pytest.raises(fl.FeatureError, match='^cheats_layout$'):
        C.apply_cheats(original, {'cheats': SUPPORTED})


@pytest.mark.parametrize('choice', [{'cheats': 'all', 'story_flag': 1}, {'cheats': 'all', 'extra': True},
                                    {'cheats': ['not-a-hash']}, {'cheats': ['deadbeef']}])
def test_invalid_requests_are_refused(choice):
    with pytest.raises(fl.FeatureError):
        C.apply_cheats(cheat_jsav(), choice)
