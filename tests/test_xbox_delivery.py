"""Delivery is complete only after lock release and a stable cloud read-back.
All storage is synthetic. No Xbox account, credentials or real cloud is contacted.
"""
import copy
from pathlib import Path
from unittest.mock import patch

import pytest
import test_xbox_save_153 as T
from xbox_cloud import uploads, errors
from xbox_cloud.common import read_json, write_json
from xbox_cloud.controller import Controller


class Delivery(T.Base):
    def edited(self):
        slot, save = self.open()
        T.app.job_patch(slot['file'], self.cash_edit(slot, 4321))
        return save

    def directory(self):
        return self.c.root / 'transfers' / self.c.transfer['id']

    def journal(self):
        return read_json(self.directory() / 'journal.json')

    def fail_release(self):
        with patch.object(self.c.storage, 'release_lock', side_effect=OSError('synthetic release timeout')):
            with pytest.raises(errors.CodedError, match='releasing the upload lock') as err:
                self.c.upload()
        assert err.value.code == 'xbox_finalize_pending'

    def test_success_requires_release_then_fresh_readback(self):
        save = self.edited()
        self.c.upload()
        j = self.journal()
        stages = [e['stage'] for e in j['events']]
        assert stages.index('CloudReadbackVerified') < stages.index('ReleaseLock') < stages.index('PostReleaseReadbackVerified') < stages.index('Complete')
        assert j['cloud_verified'] and j['release_confirmed'] and not self.c.storage.locked
        assert self.c.transfer['saves'][0]['slot'] == save['slot'] == 'SARC0003'
        assert self.c.transfer['consoleLoaded'] is False
        assert self.c.transfer['verifiedAt']

    def test_case_change_keeps_editor_receipt_and_restore_on_cloud_name(self):
        save = self.edited()
        slot = T.app.STATE['slots'][0]
        storage = self.c.storage
        original = save['container']
        current = original.lower()
        storage.entries[current] = storage.entries.pop(original)
        storage.versions[current] = storage.versions.pop(original)
        self.c.upload()
        self.c.check_transfer()
        assert self.c.transfer['saves'] == [
            {'container': current, 'slot': save['slot'], 'title': save['title']}]
        assert self.c.restore_point[1] == [current]
        assert self.c.public()['pending'] == 0
        assert T.app.STATE['slots'][0]['xboxContainer'] == current
        T.app.job_patch(slot['file'], self.cash_edit(slot, 1234))
        self.c.upload()
        self.c.upload(restore=True)
        assert storage.writes == [current] * 3
        assert self.c.transfer['status'] == 'verified'

    def test_putback_handoff_survives_restart_and_remains_undoable(self):
        save = self.edited()
        older = 'd-' + self.c.batch.name
        self.c.upload()
        edited = (self.c.batch / self.c.saves[0]['original']).read_bytes()
        with patch.object(self.c.storage, 'release_lock', side_effect=OSError('synthetic timeout')):
            with pytest.raises(errors.CodedError) as err:
                self.c.put_back(older, [save['container']])
        assert err.value.code == 'xbox_finalize_pending'
        writes = list(self.c.storage.writes)
        restarted = Controller(T.app)
        restarted.storage = self.c.storage
        restarted.load_transfer()
        assert restarted.transfer['putBack'] == older
        assert restarted.transfer['status'] == 'finalize_pending'
        assert restarted.public()['canRestore']
        restarted.finish_transfer()
        assert restarted.transfer['status'] == 'verified'
        assert restarted.transfer['saves'][0]['title'] == save['title']
        assert restarted.storage.writes == writes
        restarted.upload(restore=True)
        assert restarted.storage.writes == writes + [save['container']]
        path = self.c.root / 'transfers' / restarted.transfer['id'] / 'after-upload'
        data = next(a for c in read_json(path / 'backup.json')['containers']
                    if c['container']['fileName'] == save['container']
                    for a in c['atoms'] if a['name'] == T.app.xboxsave.BLOB_DATA)
        assert (path / data['path']).read_bytes() == edited
        restarted.storage = None

    def test_slot_removed_at_release_is_not_a_preflight_refusal(self):
        save = self.edited()
        storage = self.c.storage
        release = storage.release_lock

        def remove(uploaded=False):
            release(uploaded)
            del storage.entries[save['container']], storage.versions[save['container']]

        with patch.object(storage, 'release_lock', remove):
            with pytest.raises(errors.CodedError) as err:
                self.c.upload()
        assert err.value.code == 'xbox_cloud_copy_changed'
        assert self.journal()['outcome'] == 'cloud-changed'
        assert storage.writes == [save['container']]
        assert not self.c.transfer['cloudMatch']
        assert self.c.public()['canRestore']

    def test_failed_release_never_reports_success_and_retry_does_not_reupload(self):
        self.edited()
        self.fail_release()
        j = self.journal()
        assert j['content_verified'] and not j['cloud_verified'] and j['lock_release_failed']
        assert j['outcome'] == 'finalize-pending' and self.c.storage.locked
        assert self.c.transfer['status'] == 'finalize_pending'
        assert self.c.public()['canRestore']
        writes = list(self.c.storage.writes)
        objects = copy.deepcopy(self.c.storage.objects)
        self.c.check_transfer()
        assert self.c.transfer['cloudMatch'] is True and self.c.transfer['status'] == 'finalize_pending'
        with pytest.raises(errors.CodedError):
            self.c.upload()
        self.c.finish_transfer()
        assert self.c.transfer['status'] == 'verified' and not self.c.storage.locked
        assert self.c.storage.writes == writes and self.c.storage.objects == objects
        self.c.finish_transfer()  # a repeated click only checks the already-completed send
        assert self.c.storage.writes == writes and self.c.storage.objects == objects

    def test_cloud_change_at_release_is_not_success(self):
        save = self.edited()
        release = self.c.storage.release_lock
        def change(uploaded=False):
            release(uploaded)
            atom = self.c.storage.entries[save['container']]['atoms'][0]['atom']
            b = self.c.storage.objects[atom]
            self.c.storage.objects[atom] = bytes([b[0] ^ 1]) + b[1:]
        with patch.object(self.c.storage, 'release_lock', change):
            with pytest.raises(errors.CodedError) as err:
                self.c.upload()
        assert err.value.code == 'xbox_cloud_copy_changed'
        assert not self.journal()['cloud_verified'] and self.c.transfer['status'] != 'verified'

    def test_after_snapshot_failure_is_recoverable_without_another_write(self):
        self.edited()
        real = uploads.backup
        def fail_after(storage, out):
            if Path(out).name == 'after-upload': raise OSError('synthetic full disk')
            return real(storage, out)
        with patch.object(uploads, 'backup', fail_after):
            with pytest.raises(errors.CodedError) as err: self.c.upload()
        assert err.value.code == 'xbox_verify_pending'
        assert self.journal()['release_confirmed'] and not self.journal()['cloud_verified']
        writes = list(self.c.storage.writes)
        with patch.object(self.c.storage, 'acquire_lock', side_effect=AssertionError('already released')):
            self.c.finish_transfer()
        assert self.c.transfer['status'] == 'verified' and self.c.storage.writes == writes

    def test_prior_081_false_success_is_found_after_restart(self):
        self.edited()
        self.fail_release()
        j = self.journal()
        j.update(cloud_verified=True, outcome='verified')  # old 1.57/0.8.1 journal shape
        j.pop('release_confirmed', None)
        write_json(self.directory() / 'journal.json', j)
        restarted = Controller(T.app)
        restarted.storage = self.c.storage
        restarted.load_transfer()
        assert restarted.transfer['status'] == 'finalize_pending'
        writes = list(self.c.storage.writes)
        restarted.finish_transfer()
        assert restarted.transfer['status'] == 'verified' and self.c.storage.writes == writes
        restarted.storage = None

    def test_check_is_read_only_and_detects_a_later_console_sync(self):
        save = self.edited()
        self.c.upload()
        before = list(self.c.storage.writes)
        self.c.check_transfer()
        assert self.c.transfer['cloudMatch'] and self.c.transfer['checkedAt']
        atom = self.c.storage.entries[save['container']]['atoms'][0]['atom']
        self.c.storage.objects[atom] = b'later console save'
        with pytest.raises(errors.CodedError) as err: self.c.check_transfer()
        assert err.value.code == 'xbox_cloud_copy_changed'
        assert self.c.transfer['status'] == 'cloud_changed'
        assert self.c.storage.writes == before
        with pytest.raises(errors.CodedError): self.c.finish_transfer()
        assert self.c.storage.writes == before

    def test_recovery_refuses_another_account_before_any_lock_operation(self):
        self.edited()
        self.fail_release()
        self.c.storage.identity.xuid = '2000'
        with patch.object(self.c.storage, 'acquire_lock', side_effect=AssertionError('wrong account lock')):
            with pytest.raises(T.ToolError): self.c.finish_transfer()
        assert len(self.c.storage.writes) == 1

    def test_failed_restoration_handoff_can_be_finished(self):
        self.edited()
        self.c.upload()
        with patch.object(self.c.storage, 'release_lock', side_effect=OSError('synthetic timeout')):
            with pytest.raises(errors.CodedError): self.c.upload(restore=True)
        assert self.c.transfer['restore'] and self.c.transfer['status'] == 'finalize_pending'
        writes = list(self.c.storage.writes)
        self.c.finish_transfer()
        assert self.c.transfer['status'] == 'verified' and self.c.transfer['restore']
        assert self.c.storage.writes == writes

    def test_preflight_refusal_keeps_the_last_real_receipt(self):
        self.edited()
        self.c.upload()
        receipt = copy.deepcopy(self.c.transfer)
        with pytest.raises(T.ToolError, match='xbox_sent_already'):
            self.c.upload()
        assert self.c.transfer == receipt
        self.c.check_transfer()
        assert self.c.transfer['cloudMatch'] is True

    def test_download_does_not_hide_a_pending_handoff(self):
        self.edited()
        self.fail_release()
        receipt = self.c.transfer['id']
        writes = list(self.c.storage.writes)
        self.c.download()
        assert self.c.transfer['id'] == receipt
        assert self.c.transfer['status'] == 'finalize_pending'
        self.c.finish_transfer()
        assert self.c.transfer['status'] == 'verified'
        assert self.c.storage.writes == writes

    def test_read_only_check_detects_manifest_change_during_download(self):
        save = self.edited()
        self.c.upload()
        before = list(self.c.storage.writes)
        manifest = self.c.storage.manifest
        calls = 0
        def changing(name):
            nonlocal calls
            result, response = manifest(name)
            if name == save['container']:
                calls += 1
                if calls == 2:
                    result = copy.deepcopy(result)
                    result['changed_during_check'] = True
            return result, response
        with patch.object(self.c.storage, 'manifest', changing):
            with pytest.raises(errors.CodedError) as error:
                self.c.check_transfer()
        assert error.value.code == 'xbox_cloud_copy_changed'
        assert self.c.storage.writes == before

    def test_failed_leftover_release_remains_pending_without_new_upload(self):
        self.edited()
        self.fail_release()
        before = list(self.c.storage.writes)
        with patch.object(self.c.storage, 'release_leftover', return_value='failed', create=True):
            with pytest.raises(errors.CodedError) as error:
                self.c.finish_transfer()
        assert error.value.code == 'xbox_finalize_pending'
        assert self.c.transfer['status'] == 'finalize_pending'
        assert self.c.storage.writes == before

    def test_finish_requires_confirmation_but_read_only_check_does_not(self):
        from types import SimpleNamespace
        started = []
        with patch('xbox_cloud.controller.os', SimpleNamespace(name='nt')), \
             patch.object(T.app, 'start_job', lambda kind, fn: started.append(kind) or 1):
            with pytest.raises(T.app.Fail) as error:
                self.c.dispatch('finish', {})
            assert error.value.code == 'xbox_confirm_needed' and not started
            assert self.c.dispatch('check', {}) == {'job': 1}
            assert self.c.dispatch('finish', {'confirmed': True}) == {'job': 1}
        assert started == ['xbox-check', 'xbox-finish']


def test_crash_recovery_notifies_the_service_even_before_uploaded_flag_was_saved(tmp_path):
    from test_xbox_lock_157 import Cloud, make_storage
    lock_file = tmp_path / 'locks.json'
    original = make_storage(lock_file, Cloud())
    original.acquire_lock()
    lock_id = original.lock_ext
    assert not original.remembered_lock()['uploaded']
    # Simulate a process ending after committing the save but before finally/release.
    wire = Cloud()
    restarted = make_storage(lock_file, wire)
    assert restarted.release_leftover(uploaded=True) == 'released'
    assert wire.sent[0][:3] == ('ReleaseLock', 'DELETE', lock_id)
    assert 'newSavesUploaded=true' in wire.sent[0][3]
    assert restarted.remembered_lock() is None


class Page(T.unittest.TestCase):
    def test_pending_success_error_and_read_only_check_controls(self):
        if not T.shutil.which('node'):
            self.skipTest('Node is not installed')
        js = (T.ROOT / 'ui/xbox-download.js').read_text('utf-8')
        script = r'''
const assert=require('node:assert/strict'), handlers={}, calls=[];
let confirmations=0;
globalThis.window={SGPlatformChoice:{getPlatform:()=> 'xbox'},confirm:()=>{confirmations++;return false;}};
globalThis.document={addEventListener:(k,f)=>handlers[k]=f,documentElement:{lang:'en'}};
''' + js + r'''
const F=window.SGXboxFlow;
F.bind({refresh(){},hasDrafts:()=>false,request:async (path,body)=>{calls.push({path,body});return {};}});
// An idle state poll must not erase an open local setup after acknowledgement.
const idle={xboxCloud:{connected:true,batch:'test',keys:true,saves:[{container:'A',slot:'SARC0003'},{container:'B',slot:'SARC0015'}]},job:{}};
F.update(idle);
handlers.change({target:{id:'',matches:()=>true,checked:true}});
F.go('operations');
const panel={dataset:{},innerHTML:'',querySelector:()=>true};
F.renderInto(panel);
assert(panel.innerHTML.includes('id="xbox-setup"'));
panel.innerHTML='setup being edited';
F.update(idle);F.renderInto(panel);
assert.equal(panel.innerHTML,'setup being edited');
const cloud={connected:true,batch:'test',pending:0,sent:true,transfer:{id:'1'.repeat(32),status:'finalize_pending',saves:[{slot:'SARC0003',title:'<Mission>'},{slot:'SARC0015',title:'End of the Road'}]}};
const main={dataset:{},innerHTML:'',querySelector:()=>null};
const show=(status,job={})=>{cloud.transfer.status=status; F.update({xboxCloud:cloud,job});F.go('send');F.renderInto(main);return main.innerHTML;};
assert.equal(F.saveBarAction(), '');
cloud.pending=1;F.update({xboxCloud:cloud,job:{}});
assert(F.saveBarAction().includes('Finish cloud handoff'));
cloud.transfer.status='verified';F.update({xboxCloud:cloud,job:{}});
assert(F.saveBarAction().includes('data-xbox-action="send-edits"'));
assert(F.saveBarAction().includes('btn primary'));
assert(F.saveBarAction(true).includes('disabled'));
cloud.pending=0;
let html=show('finalize_pending');
assert(html.includes('Cloud handoff is not confirmed'));
assert(html.includes('data-xbox-action="finish"'));
assert(!html.includes('data-xbox-action="upload"'));
assert(!html.includes('Cloud upload completed'));
assert(html.includes('Manual save 4') && html.includes('Autosave') && html.includes('&lt;Mission&gt;'));
const click=action=>handlers.click({target:{closest:s=>s==='[data-xbox-action]'?{dataset:{xboxAction:action}}:null},preventDefault(){},stopImmediatePropagation(){}});
click('finish');assert.equal(confirmations,1);assert.equal(calls.length,0);
click('check');
setImmediate(()=>{
 assert.equal(confirmations,1);assert.deepEqual(calls,[{path:'/api/xbox-cloud/check',body:{}}]);
 html=show('verified');assert(html.includes('Cloud upload completed and verified after releasing the upload lock.'));
 assert(!html.includes('data-xbox-action="finish"'));
 assert(html.includes('Cloud verification does not confirm that the console has loaded it.'));
 html=show('verified',{kind:'xbox-check',status:'error',error:{code:'xbox_network'},log:[]});
 assert(!html.includes('Cloud upload completed'));assert(html.includes('cloud storage from this computer'));
 html=show('cloud_changed',{kind:'xbox-check',status:'error',error:{code:'xbox_cloud_copy_changed',detail:'synthetic detail'},log:[]});
 assert(html.includes('cloud copy no longer matches'));assert(!html.includes('Cloud upload completed'));
 console.log('delivery UI states and actions passed');
});
'''
        result = T.nodescript.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('actions passed', result.stdout)
