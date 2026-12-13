"""Coast must preserve the control inventory from the previous Windows release."""
import importlib.util
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('ui_audit', ROOT / 'scripts/audit_ui_controls.py')
ui = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ui)


def test_pre_coast_inventory_is_retained():
    original = ui.baseline()
    assert original['source'] == '9ebaac86b1fbbde3526730b1a5de5eb8c6d0bb50'
    old = original['controls']
    assert len(old['actions']) == 557 and len(old['sections']) == 15
    assert set(old['actions']) <= set(old['dispatch']) | {entry.split(':')[0] for entry in old['aliases']}
    ui.compare(old, ui.inventory(ui.ui_sources(ROOT / 'ui')))


def test_coast_resources():
    ui.check_assets(ROOT / 'ui')


def test_incomplete_bundle_fails_even_when_files_exist(tmp_path):
    shutil.copytree(ROOT / 'ui/coast', tmp_path / 'coast')
    shutil.copyfile(ROOT / 'ui/index.html', tmp_path / 'index.html')
    (tmp_path / 'coast/garage.css').write_text('/* pending */', 'utf-8')
    with pytest.raises(ValueError, match='Placeholder Coast resource: coast/garage.css'):
        ui.check_assets(tmp_path)


# Isolated examples exercise the detector itself without depending on live wording or layout.
SOURCES = {
    'index.html': '<html><main id="main"></main></html>',
    'app.js': """
        const STEPS = [['edit','Edit']];
        const SECTIONS = [['money','Money'], ['garage','Garage']];
        const TASKS = [['cars','Cars','Edit','car','garage','']];
        const MORE_TOOLS = ['garage'];
        const content = `<button data-act="ga-refuel"></button><input data-ammo-custom>`;
        btn('cons-max', 'Max');
        if (a === 'ga-refuel') refuel();
        document.querySelector('[data-act="ga-refuel"]').focus();
    """,
    'xbox-download.js': """
        const steps = [['operations','Operations']];
        button('send-edits', 'Send to Xbox');
        const primary = ['upload','send-edits'].includes(action);
        async function perform(action) {
            if (['upload','send-edits'].includes(action)) send();
  }
    """,
}


@pytest.mark.parametrize('path, old, new, lost', [
    ('app.js', '<button data-act="ga-refuel">', '<button>', 'actions: ga-refuel'),
    ('app.js', "a === 'ga-refuel'", "a === 'different'", 'dispatch: ga-refuel'),
    ('app.js', "btn('cons-max', 'Max')", "", 'generatedActions: cons-max'),
    ('app.js', 'data-ammo-custom', 'data-nothing', 'dataAttributes: ammo-custom'),
    ('app.js', "'car','garage'", "'car','money'", 'tasks: cars:garage'),
    ('xbox-download.js', "button('send-edits'", "button('next'", 'xboxButtons: send-edits'),
    ('xbox-download.js', "if (['upload','send-edits']", "if (['upload']", 'xboxDispatch: send-edits'),
])
def test_lost_controls_or_dispatch_block_the_build(path, old, new, lost):
    edited = {**SOURCES, path: SOURCES[path].replace(old, new)}
    with pytest.raises(ValueError, match=lost):
        ui.compare(ui.inventory(SOURCES), ui.inventory(edited))


def test_relayout_and_additions_are_allowed():
    edited = {**SOURCES, 'index.html': '<main class="coast" id="main"><button data-act="new">New</button></main>'}
    ui.compare(ui.inventory(SOURCES), ui.inventory(edited))
