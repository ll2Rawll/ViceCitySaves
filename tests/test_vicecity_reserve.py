"""BuckMe reserve: synthetic file guarantees, not a simulation of the game's payment loop."""
import json

import pytest
import synth
import money as M
import copyedits
import savedit
from test_money_pending import make_save, item_of, ledger_pending


def premium(**kw):
    return make_save(tier=4, bank_vals={0: 15000, 1: 85000, 2: 400000, 3: 1500000}, **kw)


def edit(b, total):
    return M.reserve_change(M.scan(b), 0, total)


def entry(eid, amount, balance=-1):
    row = json.loads(M._pending_entry_bytes(eid, 0xc0000003, amount, f'00000000-0000-0000-0000-{eid:012d}'))
    row[M.K_BALANCE] = balance
    return row


@pytest.mark.parametrize('total,checking,count', [
    (0, 0, 0), (1, 1, 0), (999999, 999999, 0), (1000000, 1000000, 0),
    (2000000, 2000000, 0), (2000001, 1000001, 1), (3000000, 2000000, 1),
    (7350000, 1350000, 6), (49999999, 1999999, 48), (50000000, 2000000, 48)])
def test_real_patch_exact_total_chunks_stats_and_idempotence(total, checking, count):
    b = premium()
    before = M._inventory(synth.sections(b)[M.SEC_INV], 0)['items_n']
    out, log = savedit.apply(b, {'money': [edit(b, total)]})
    info = M.scan(out)
    assert item_of(out, 'bank')['value'] == checking <= 2000000
    assert item_of(out, 'bank')['max'] == 2000000
    assert item_of(out, 'pending')['value'] == total - checking
    active = [x for x in ledger_pending(out) if M._is_pending_active(x)]
    assert len(active) == count
    assert all(x[M.K_DELTA] == 1000000 for x in active)
    assert len({x[M.K_PENDING_UUID]['$data'] for x in active}) == count
    assert info['stats'][10:12] == [total, total]
    assert info['ledger_last']['balance'] == checking
    assert M._inventory(synth.sections(out)[M.SEC_INV], 0)['items_n'] <= before + 1
    assert savedit.apply(b, {'money': [edit(b, total)]})[0] == out
    assert M.patch(out, [edit(out, total)])[0] == out


@pytest.mark.parametrize('total', [-1, 50000001, 1.5, True, False, '50000000', None, float('nan'), float('inf')])
def test_strict_total_validation(total):
    with pytest.raises(M.SaveError, match='reserve_amount'):
        edit(premium(), total)


@pytest.mark.parametrize('tier', [1, 2, 3])
def test_lower_tier_never_silently_upgraded(tier):
    b = make_save(tier=tier)
    assert not item_of(b, 'bank')['reserve']['available']
    with pytest.raises(M.SaveError, match='reserve_tier'):
        edit(b, 50000000)


def test_no_pending_ledger_refused():
    b = premium(with_ledger=False)
    with pytest.raises(M.SaveError, match='reserve_layout'):
        edit(b, 50000000)


def test_existing_uneven_queue_rebuilt_even_at_same_pending_amount():
    completed = entry(280, 75000, 500000)
    old = [entry(281, 750000), entry(282, 1250000)]
    b = premium(pending_qty=2000000, pending_entries=[completed] + old)
    out, _ = M.patch(b, [edit(b, 4000000)])
    assert ledger_pending(out)[0] == completed
    assert [x[M.K_DELTA] for x in ledger_pending(out)[1:]] == [1000000, 1000000]
    assert all(x[M.K_ENTRY] > 310 for x in ledger_pending(out)[1:])


def test_matching_game_entries_preserved_when_raising_and_completed_when_lowering():
    completed, active = entry(270, 50000, 1500000), entry(280, 1000000)
    b = premium(pending_qty=1000000, pending_entries=[completed, active])
    out, _ = M.patch(b, [edit(b, 50000000)])
    assert ledger_pending(out)[:2] == [completed, active]
    assert len(ledger_pending(out)) == 49
    low, _ = M.patch(out, [edit(out, 2500000)])
    assert ledger_pending(low)[0] == completed
    assert len(ledger_pending(low)) == 2
    zero, _ = M.patch(low, [edit(low, 0)])
    assert ledger_pending(zero) == [completed]


def test_history_is_not_discarded_to_fit_payments():
    b = premium(pending_entries=[entry(400+i, 500, 1000) for i in range(60)])
    with pytest.raises(M.SaveError, match='reserve_history_full'):
        M.patch(b, [edit(b, 50000000)])
    out, _ = M.patch(b, [edit(b, 10000000)])
    assert ledger_pending(out)[:60] == ledger_pending(b)


@pytest.mark.parametrize('key,value', [('value', 1), ('newValue', 3000000), ('pendingValue', 1), ('idx', 0), ('inv', True)])
def test_stale_or_tampered_request_cannot_partially_apply(key, value):
    b = premium()
    request = edit(b, 50000000)
    request[key] = value
    with pytest.raises(M.SaveError):
        M.patch(b, [request])


def test_conflicting_edits_refused_and_copy_retains_atomic_plan():
    b = premium()
    req = edit(b, 50000000)
    p = item_of(b, 'pending')
    with pytest.raises(M.SaveError, match='reserve_conflict'):
        M.patch(b, [req, dict(inv=0, idx=p['idx'], value=0, newValue=123)])
    for flag in ('repair', 'stacks'):
        with pytest.raises(M.SaveError, match='reserve_conflict'):
            M.patch(b, [dict(req, **{flag: True})])
    skipped = []
    copied = copyedits._money(b, premium(), [req], skipped)
    assert skipped == [] and copied == [req]
    assert item_of(M.patch(b, copied)[0], 'pending')['value'] == 48000000
    assert copyedits._money(b, make_save(tier=2), [req], skipped) == []
    assert skipped[0]['why'] == 'reserve_tier'


def test_inflated_box_capacity_and_inconsistent_stats_refused():
    inflated = make_save(tier=4, bank_vals={0: 15000, 1: 85000, 2: 400000, 3: 2000000})
    with pytest.raises(M.SaveError, match='reserve_tier'):
        edit(inflated, 50000000)
    b = premium()
    secs = synth.sections(b)
    secs[M.SEC_STAT] = secs[M.SEC_STAT].replace(b'2000000', b'1234567')
    bad = synth.container(list(secs.items()))
    with pytest.raises(M.SaveError, match='reserve_stats'):
        edit(bad, 50000000)


def test_existing_extra_stacks_emptied_without_increasing_native_limit():
    b = premium()
    bank = item_of(b, 'bank')
    stacked, _ = M.patch(b, [dict(inv=0, idx=bank['idx'], value=bank['value'], newValue=4500000, stacks=True)])
    out, _ = M.patch(stacked, [edit(stacked, 50000000)])
    assert item_of(out, 'bank')['value'] == item_of(out, 'bank')['max'] == 2000000
    v = M._inventory(synth.sections(out)[M.SEC_INV], 0)
    assert all(v['qty'][r] == 0 for box in M._account(v, 'bank') for r in box['rows'][1:])
    assert M.scan(out)['stats'][10:12] == [50000000, 50000000]


def test_reserve_can_combine_with_wallet_edit_and_preserves_unrelated_data():
    secs = synth.sections(premium())
    txt = secs[M.SEC_INV]
    txt, row, _ = M._add_row(txt, 0, M._inventory(txt, 0), 0, M.MONEY_CAT, M.CASH_SLOT, 500)
    secs[M.SEC_INV] = txt
    doc = json.loads(secs[M.SEC_STAT])
    st = doc['$0x7a47cb05']['$0x0635cbd9']['$0x97232209']
    st['$0x450ce2f0']['$data'][11] += 500
    st['$0x450ce2f0']['$data'][12] = 500
    st['$0x46be9d78']['$data'][12] = 1
    st['$0x92f37a48']['$data'][12] = M.STAT_CASH
    secs[M.SEC_STAT] = json.dumps(doc, separators=(',', ':')).encode()
    sentinel = b'{"unchanged":"story, rewards and other accounts"}'
    b = synth.container(list(secs.items()) + [(0x12345678, sentinel)])
    request = edit(b, 50000000)
    wallet = dict(inv=0, idx=row, value=500, newValue=750)
    out, _ = savedit.apply(b, {'money': [request, wallet]})
    assert item_of(out, 'cash')['value'] == 750
    assert M.scan(out)['stats'][10:13] == [50000000, 50000750, 750]
    assert synth.sections(out)[0x12345678] == sentinel


def test_inconsistent_combined_counter_is_refused_before_writing():
    secs = synth.sections(premium())
    doc = json.loads(secs[M.SEC_STAT])
    doc['$0x7a47cb05']['$0x0635cbd9']['$0x97232209']['$0x450ce2f0']['$data'][11] = 0
    secs[M.SEC_STAT] = json.dumps(doc, separators=(',', ':')).encode()
    with pytest.raises(M.SaveError, match='reserve_stats'):
        edit(synth.container(list(secs.items())), 50000000)
