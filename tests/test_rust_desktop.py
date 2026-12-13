"""Portable checks for the installed-service entry point and Windows process audit."""
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import psutil
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import check_windows_desktop as desktop  # noqa: E402


@pytest.mark.parametrize('args, expected', [
    ([], ['--no-browser']),
    (['--open'], ['--no-browser', '--open']),
    (['--port', '7345'], ['--no-browser', '--port', '7345']),
    (['--no-browser', '--port', '7345'], ['--no-browser', '--port', '7345']),
    (['--mod', 'poc.dt_download', '--help'], ['--mod', 'poc.dt_download', '--help']),
    (['--mod', 'worker', '--output', 'Un dossier é'], ['--mod', 'worker', '--output', 'Un dossier é']),
])
def test_engine_hook_keeps_workers_intact_and_never_launches_the_old_ui(monkeypatch, args, expected):
    monkeypatch.setattr(sys, 'argv', ['ViceCityEngine.exe', *args])
    runpy.run_path(str(ROOT / 'packaging/windows/engine_mode.py'))
    assert sys.argv[1:] == expected


@pytest.mark.parametrize('dll', ['python3.dll', 'Python312.dll', 'python313t.dll', 'Python.Runtime.dll',
                                 'clr.dll', 'CoreCLR.dll', 'mscorwks.dll', 'clrjit.dll'])
def test_host_runtime_detection_uses_the_mapped_library_name(dll):
    paths = [r'C:\Python312\kernel32.dll', r'C:\WebView2\WebView2Loader.dll']
    assert not desktop.runtime_modules(paths)
    assert desktop.runtime_modules([*paths, 'C:\\Program Files\\' + dll]) == {dll.lower()}


def test_process_audit_rejects_a_second_engine_or_an_interpreter_in_the_window(monkeypatch, tmp_path):
    def process(pid, filename, dll):
        path = str(tmp_path / filename)
        proc = Mock(pid=pid, info={'exe': path})
        proc.exe.return_value = path
        proc.memory_maps.return_value = [SimpleNamespace(path=dll)]
        proc.memory_info.return_value = SimpleNamespace(rss=1024)
        return proc

    host = process(1, 'ViceCitySaves.exe', 'kernel32.dll')
    engine = process(2, 'ViceCityEngine.exe', 'python312.dll')
    engine.ppid.return_value = host.pid
    engine.cmdline.return_value = [engine.exe(), '--no-browser']
    browser = Mock()
    browser.name.return_value = 'msedgewebview2.exe'
    host.children.return_value = [engine, browser]
    instances = [host, engine]
    monkeypatch.setattr(psutil, 'process_iter', lambda attrs: iter(instances))
    exe = Path(host.exe())
    assert desktop.process_metrics(exe, host, engine)['webView2Processes'] == 1
    instances.append(process(3, 'ViceCityEngine.exe', 'python312.dll'))
    with pytest.raises(AssertionError, match='one host and one engine'):
        desktop.process_metrics(exe, host, engine)
    instances.pop()
    host.memory_maps.return_value.append(SimpleNamespace(path='python312.dll'))
    with pytest.raises(AssertionError, match='Python or .NET'):
        desktop.process_metrics(exe, host, engine)
