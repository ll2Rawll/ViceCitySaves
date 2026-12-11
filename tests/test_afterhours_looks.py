"""Collection safety: real writer round trips and the UI's shared slot allocator.

Synthetic saves only. These checks do not claim the game keeps an experimental
outfit after loading, or that a trunk assignment has been written.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import synth  # noqa: F401
import afterhourslooks as A
import featurelib as fl
import moddedlooks as M
import outfiteditor as X
import outfits as O
import test_outfits as T

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui/app.js').read_text(encoding='utf-8')


def block(start, end):
    at = APP.index(start)
    return APP[at:APP.index(end, at)]


class Collection(unittest.TestCase):
    def test_unique_recipes_and_actual_model_art(self):
        old = {tuple(map(tuple, lk['kits'])) for lk in M.LOOKS if lk.get('group') != 'afterhours'}
        inventory = json.loads((ROOT / 'ui/assets/afterhours/models.json').read_text(encoding='utf-8'))
        for who in ('jason', 'lucia'):
            looks = [lk for lk in A.LOOKS if lk['who'] == who]
            self.assertEqual(len(looks), 20)
            recipes = [tuple(sorted(map(tuple, lk['kits']))) for lk in looks]
            self.assertEqual(len(set(recipes)), 20)
            for lk in looks:
                self.assertNotIn(tuple(map(tuple, lk['kits'])), old)
                self.assertEqual(len(inventory[lk['id']]), len(lk['kits']))
                raw = (ROOT / 'ui/assets/afterhours' / (lk['id'] + '.webp')).read_bytes()
                self.assertEqual(raw[:4], b'RIFF')
                self.assertGreater(len(raw), 1000)

    def test_ten_at_once_and_preserve_every_other_section(self):
        # Two separate batches exercise every new recipe through the real writer.
        for offset in (0, 10):
            edit = {}
            for who in ('jason', 'lucia'):
                looks = [lk for lk in A.LOOKS if lk['who'] == who][offset:offset + 10]
                edit[who] = {'slots': {f'{sl:08x}': M.target(lk) for sl, lk in zip(O.LISTED, looks)}}
            b = T.save()
            out, _ = X.apply(b, edit)
            self.assertEqual(X.apply(out, edit), (out, []))
            before, after = fl.Save(b), fl.Save(out)
            for e, s in zip(before.ents, before.secs):
                if e[0] not in (O.SEC, T.M.SEC_INV):
                    self.assertEqual(s, after.text(e[0]))
            for who, data in edit.items():
                recs = X._recs(X._entry(json.loads(after.text(O.SEC)), who))
                for sl, target in data['slots'].items():
                    kits, _, _ = recs[int(sl, 16)]
                    self.assertEqual([[f'{g:08x}', f'{s:08x}'] for g, s in kits], target['kits'])
                self.assertEqual(recs[O.HIDDEN], ([], 0, 0))

    def test_capabilities_are_truthful(self):
        limits = M.read()['collectionLimits']
        self.assertEqual(limits, dict(savedPerCharacter=10, trunkPerCharacter=5,
                                      trunkAssignment=False, invisibilityVerified=False))
        self.assertIn('Automatic trunk assignment is not available', APP)
        self.assertIn('not exclusive unlocks', APP)

    def test_clothing_states_do_not_depend_on_an_empty_wardrobe(self):
        # A real non-BASE trouser state means BASE cannot be inferred for every
        # other item at that slot. New recipes need their own state evidence.
        b = T.save(lucia={0xe251a9c6: ([(0x375af2f1, 0xdaff4881)], T.OUTFIT, 0)})
        for lk in A.LOOKS:
            got = X.check(b, {lk['who']: {'slots': {'563e915a': M.target(lk)}}})
            self.assertLessEqual(set(got[lk['who']]['563e915a']), set(X.ALLOWED_CODES), lk['id'])


@unittest.skipUnless(shutil.which('node'), 'Node.js required')
class Allocation(unittest.TestCase):
    def run_case(self, scenario):
        # Execute the actual browser allocator, duplicate detection and undo.
        # Only the UI side effects / data stores are stubbed.
        setup = r"""
const sc = SCENARIO, draft = sc.draft || {}, S = {wd:{}}, OE = {hist:{}};
const keys = ['563e915a','6d89bedc','880274e1','9c0b9d3b','9dc7a0b3','a1205245','b8a05664','ca6379ea','e251a9c6','fd375f91','fefd631d'];
const looks = Array.from({length:20},(_,i)=>({id:'look'+i,target:{kits:[[String(i).padStart(8,'0'),'44e21c90']],label:'cbe62f7c',flag:0,allowUnwritten:true}}));
const c = {outfitSlots:keys.map((slot,i)=>({slot,number:i+1,listed:slot!=='a1205245',
  worn:(sc.worn||[]).includes(slot),empty:!(sc.full||[]).includes(slot),kits:sc.saved?.[slot]||[]})), outfits:(sc.picks||[]).map(id=>({id}))};
const draftOf=()=>draft, ofChar=()=>c, ofLimit=()=>10;
const ofPicks=()=>sc.picks||[], ofClears=()=>draft.outfits?.clear||[], ofPlaces=()=>({});
const ofAuto=()=>c.outfits;
function oeSet(file,who,slot,target){
  (OE.hist[file] ||= []).push(JSON.stringify({oe:draft.outfitEditor||{}}));
  ((draft.outfitEditor ||= {})[who] ||= {slots:{}}).slots[slot]=target;
  if(draft.outfits?.clear) draft.outfits.clear=draft.outfits.clear.filter(s=>s!==slot);
}
function ofSetDraft(){throw Error('Unexpected single-slot undo');}
""".replace('SCENARIO', json.dumps(scenario))
        code = setup + block('  function ofSlotPlan(file, who) {', '  const ofRoom = ')
        code += "\nconst ofLeft = (file,who) => Math.max(0,ofSlotPlan(file,who).room-ofAuto().length);\n"
        code += block('  const mdSignature = ', '  const mdCollection = ')
        code += block('  function mdStage(file, who, looks) {', '  function mdCollectionHtml(')
        code += block('  function oeUndoStep(file) {', '  const oeSame = ')
        code += r"""
const before=JSON.stringify(draft);
const chosen=(sc.choose||looks.map((_,i)=>i)).map(i=>looks[i]);
const first=mdStage('file','lucia',chosen);
const after=JSON.parse(JSON.stringify(draft));
const second=mdStage('file','lucia',chosen);
const steps=OE.hist.file.length;
oeUndoStep('file');
console.log(JSON.stringify({first,second,after,undone:draft,steps}));
"""
        p = subprocess.run(['node', '-e', code], capture_output=True, text=True, timeout=20)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_add_all_caps_at_ten_skips_hidden_and_repeated_click(self):
        r = self.run_case({})
        self.assertEqual(len(r['first']['added']), 10)
        self.assertEqual(len(r['first']['left']), 10)
        self.assertNotIn('a1205245', r['after']['outfitEditor']['lucia']['slots'])
        self.assertEqual(r['second']['added'], [])
        self.assertEqual(r['steps'], 1)
        self.assertEqual(r['undone']['outfitEditor'], {})

    def test_existing_active_and_story_reserved_slots_preserved(self):
        r = self.run_case({'full':['563e915a','6d89bedc'], 'worn':['880274e1'], 'picks':['story']})
        slots = r['after']['outfitEditor']['lucia']['slots']
        self.assertTrue(set(slots).isdisjoint({'563e915a','6d89bedc','880274e1','a1205245'}))
        self.assertEqual(len(slots), 7)

    def test_saved_recipe_skipped_even_if_reordered_or_renamed(self):
        r = self.run_case({'full':['563e915a'], 'saved':{'563e915a':[{'id':'00000000','state':'44e21c90'}]}, 'choose':[0,1]})
        self.assertEqual(r['first']['added'], ['look1'])

    def test_selected_only_and_batch_undo_restores_clears(self):
        r = self.run_case({'full':['563e915a'], 'draft':{'outfits':{'clear':['563e915a']}}, 'choose':[18,19]})
        self.assertEqual(r['first']['added'], ['look18','look19'])
        self.assertIn('563e915a', r['after']['outfitEditor']['lucia']['slots'])
        self.assertEqual(r['undone']['outfits'], {'clear':['563e915a']})

    def test_full_save_never_overwritten(self):
        full = [f'{s:08x}' for s in O.LISTED]
        r = self.run_case({'full':full})
        self.assertEqual(r['first']['added'], [])
        self.assertEqual(r['steps'], 0)
        self.assertNotIn('outfitEditor', r['after'])

    def test_saved_status_uses_applied_edits_after_reload(self):
        code = block('  const mdSignature = ', '  // a free slot for a look:')
        code += """
const lk = {target:{kits:[['12345678','44e21c90']]}};
const row = {slot:'563e915a',edited:true};
const s = {applied:{outfitEditor:{lucia:{slots:{'563e915a':lk.target}}}}};
if(!mdSaved(s,'lucia',row,lk)) throw Error('Applied recipe shown as staged');
if(mdSaved({},'lucia',row,lk)) throw Error('Unsaved recipe shown as saved');
if(!mdSaved({},'lucia',{edited:false},lk)) throw Error('Original recipe shown as staged');
"""
        p = subprocess.run(['node','-e',code], capture_output=True, text=True, timeout=20)
        self.assertEqual(p.returncode, 0, p.stderr)


if __name__ == '__main__':
    unittest.main()
