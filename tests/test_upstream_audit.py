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
    assert report['baselineFiles'] == 787
    assert report['unchangedFiles'] + report['reviewedChanges'] == report['baselineFiles']
    assert report['missingFiles'] == report['removedDefinitions'] == []
    assert {'xbox_cloud.controller', 'xbox_cloud.uploads', 'xboxsave', 'vehiclefuel', 'vehicleunderglow'} <= set(report['engineModules'])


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
