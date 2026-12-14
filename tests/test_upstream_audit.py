"""The release gate must reject missing or unreviewed upstream runtime code."""
import importlib.util
from pathlib import Path
from unittest.mock import patch
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('vcs_audit', ROOT / 'scripts/audit_upstream_engine.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def test_current_runtime_is_complete():
    report = audit.audit()
    assert report['upstreamVersion'] == '1.61.0'
    assert report['upstreamCommit'] == 'bed8c3cf53f43b9955e6d86010736a033fb7604d'
    assert report['baselineFiles'] == 821
    assert report['unchangedFiles'] + report['reviewedChanges'] == report['baselineFiles']
    assert report['missingFiles'] == report['removedDefinitions'] == []
    assert {'xbox_cloud.controller', 'xbox_cloud.uploads', 'xboxsave'} <= set(report['engineModules'])
    assert {'buildpreset', 'mmhq', 'invslots', 'npcdress', 'removedsaves', 'sendtool', 'stdfds', 'pagecheck'} <= set(report['engineModules'])
    assert {'engine/bodysliders.json', 'ui/appearance.js', 'ui/colour-vision.js', 'ui/i18n/zh-TW.json'} <= set(report['files'])
    assert {'keepawake', 'missionbios', 'missionbios_gtabase', 'missions', 'privports', 'vodka'} <= set(report['engineModules'])
    assert {'ui/npcfaces.js', 'ui/wardrobe/viewer-npc.js'} <= set(report['files'])
    # A complete upstream tree alone does not guarantee the fork features ship.
    fork_modules = {'afterhourslooks', 'bmxbuilddata', 'desktop_shell', 'desktop_startup',
                    'streetbuilddata', 'streetbuilds', 'vehiclefuel', 'vehicleunderglow',
                    'vehiclewheels', 'vehiclewheels_data', 'windows_lifecycle'}
    assert {'engine/' + name + '.py' for name in fork_modules} <= set(report['addedFiles'])
    assert fork_modules <= set(report['engineModules'])


@pytest.mark.parametrize('source, frozen', [
    ('engine/bodysliders.json', 'bodysliders.json'),
    ('vendor/poc/templates/single-save.db', 'poc/templates/single-save.db'),
])
def test_frozen_data_must_be_complete_and_beside_its_module(tmp_path, source, frozen):
    data = (ROOT / source).read_bytes()
    report = {'files': {source: audit.digest(data, source)}}
    # The source layout alone would silently disable sliders or break a frozen worker.
    (tmp_path / source).parent.mkdir(parents=True)
    (tmp_path / source).write_bytes(data)
    with pytest.raises(AssertionError, match='Missing installed resource: ' + frozen):
        audit.verify_bundle(tmp_path, None, report)
    (tmp_path / frozen).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / frozen).write_bytes(b'{}')
    with pytest.raises(AssertionError, match='Installed resource differs: ' + frozen):
        audit.verify_bundle(tmp_path, None, report)


def test_missing_upstream_resource_blocks_build():
    original = Path.is_file
    missing = ROOT / 'engine/xbox_cloud/windows/native_storage_broker.ps1'
    with patch.object(Path, 'is_file', lambda p: False if p == missing else original(p)):
        with pytest.raises(ValueError, match='Missing upstream runtime file'):
            audit.audit()


def test_unreviewed_engine_change_blocks_build():
    original = Path.read_bytes
    changed = ROOT / 'engine/xbox_cloud/uploads.py'
    with patch.object(Path, 'read_bytes', lambda p: original(p) + b'\n' if p == changed else original(p)):
        with pytest.raises(ValueError, match='Unreviewed runtime difference'):
            audit.audit()


def test_line_endings_are_normalized_only_for_windows_scripts():
    assert audit.digest(b'a\r\nb', 'broker.ps1') == audit.digest(b'a\nb', 'broker.ps1')
    assert audit.digest(b'a\r\nb', 'blob.bin') != audit.digest(b'a\nb', 'blob.bin')
