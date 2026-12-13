"""Self-contained Windows build. Run from the repository with PyInstaller."""
import json
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules, collect_data_files, copy_metadata

root = Path(SPECPATH).parents[1]
paths = [str(root / name) for name in ('engine', 'engine/workers', 'vendor')]
sys.path[:0] = paths
metadata = json.loads((root / 'VICECITYSAVES.json').read_text())
version = metadata['version']
version_tuple = tuple(map(int, version.split('.'))) + (0,)
version_file = root / 'build_out' / 'windows-version.txt'
version_file.parent.mkdir(exist_ok=True)
version_file.write_text('''VSVersionInfo(
  ffi=FixedFileInfo(filevers=%r, prodvers=%r, mask=0x3f, flags=0,
                   OS=0x40004, fileType=1, subtype=0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'ViceCitySaves contributors'),
    StringStruct('FileDescription', 'ViceCitySaves'),
    StringStruct('FileVersion', %r), StringStruct('ProductVersion', %r),
    StringStruct('ProductName', 'ViceCitySaves'),
    StringStruct('OriginalFilename', 'ViceCitySaves.exe'),
    StringStruct('LegalCopyright', 'GPL-3.0; see LICENSE, NOTICE and CREDITS.md')
  ])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])])
''' % (version_tuple, version_tuple, version, version), encoding='utf-8')

# Worker entry points are selected at runtime with --mod. Include every engine
# module, and retain the source workers/vendor tree those entry points load.
modules = sorted(p.stem for p in (root / 'engine').glob('*.py') if p.stem != 'main')
modules += collect_submodules('xbox_cloud')
modules += collect_submodules('poc')
modules += sorted(p.stem for p in (root / 'engine' / 'workers').glob('*.py'))
modules += ['webview.platforms.winforms', 'webview.platforms.edgechromium', 'clr', 'pythonnet']
data = [(str(root / name), name) for name in ('ui', 'vendor')]
# charlooks opens this table relative to its frozen module, at the bundle root.
data += [(str(root / 'engine' / 'bodysliders.json'), '.')]
# dt_metadata can also load as a compiled module rather than via vendor/.
data += [(str(root / 'vendor' / 'poc' / 'templates'), 'poc/templates')]
data += [(str(root / 'engine' / 'workers'), 'engine/workers'),
         (str(root / 'engine' / 'xbox_cloud' / 'windows'), 'xbox_cloud/windows')]
data += [(str(root / name), '.') for name in
         ('VICECITYSAVES.json', 'LICENSE', 'NOTICE', 'CREDITS.md', 'README.md')]
data += [(str(root / 'build_out' / 'engine-audit.json'), '.')]
data += collect_data_files('webview')
for dependency in ('pywebview', 'pythonnet', 'clr_loader', 'proxy_tools', 'bottle',
                   'typing_extensions', 'cryptography', 'psutil', 'cffi', 'pycparser'):
    data += copy_metadata(dependency)
python_license = Path(sys.base_prefix) / 'LICENSE.txt'
if python_license.exists():
    data += [(str(python_license), 'licenses/python')]
a = Analysis([str(root / 'engine' / 'main.py')], pathex=paths,
             binaries=[], datas=data, hiddenimports=modules, hookspath=[],
             hooksconfig={}, runtime_hooks=[], excludes=[], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='ViceCitySaves',
          debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
          console=False, icon=str(root / 'assets' / 'vicecitysaves.ico'),
          version=str(version_file), contents_directory='app')
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='ViceCitySaves')
