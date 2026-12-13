#!/usr/bin/env python3
"""Regenerate the Windows desktop notices from the locked Cargo packages."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = ROOT / 'desktop'
NOTICES = DESKTOP / 'THIRD-PARTY-NOTICES.txt'
EXTRA = ROOT / 'packaging' / 'windows' / 'licenses'

# The webview2-rs crates omit the repository's LICENSE. The locked releases
# share the MIT text from the repository below. The static x64 loader matches
# build/native/x64/WebView2LoaderStatic.lib in this NuGet package.
# https://github.com/wravery/webview2-rs/blob/edc2caf886175ccaebe86078c9cfe1ae2a187328/LICENSE
SDK = 'https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3800.47'
LOADER_SHA256 = '89c6b872783b8f6c3cedbff618adb42082d455c615453ae10cfc753f1e8f25d8'


def read(path):
    return '\n'.join(line.rstrip() for line in path.read_text('utf-8-sig').splitlines()).rstrip()


def license_text(package):
    name = package['name']
    root = Path(package['manifest_path']).parent
    license_id = package['license'] or ''
    if license_id == 'Unicode-3.0':
        return read(root / 'LICENSE')
    if license_id == '(MIT OR Apache-2.0) AND Unicode-3.0':
        return read(root / 'LICENSE-MIT') + '\n\n' + read(root / 'LICENSE-UNICODE')
    if 'MIT' not in license_id.replace('/', ' OR ').split(' OR ') or ' AND ' in license_id:
        raise ValueError(f'Review license for {name} ({license_id})')
    if name == 'r-efi':
        return read(root / 'AUTHORS')
    if name in ('webview2-com', 'webview2-com-sys', 'webview2-com-macros'):
        if name == 'webview2-com-sys':
            loader = root / 'x64' / 'WebView2LoaderStatic.lib'
            if hashlib.sha256(loader.read_bytes()).hexdigest() != LOADER_SHA256:
                raise ValueError('Review the new WebView2 SDK license and notices before packaging.')
        return read(EXTRA / 'webview2-rs-LICENSE.txt')
    files = {p.name.upper(): p for p in root.iterdir()}
    terms = read(files.get('LICENSE-MIT', root / 'LICENSE'))
    for filename in ('COPYRIGHT', 'NOTICE'):
        if filename in files:
            terms += '\n\n' + read(files[filename])
    return terms


def generate():
    metadata = json.loads(subprocess.check_output(
        ['cargo', 'metadata', '--locked', '--format-version', '1'], cwd=DESKTOP))
    groups = {}
    for package in sorted(metadata['packages'], key=lambda p: (p['name'], p['version'])):
        if package['id'] == metadata['resolve']['root']:
            continue
        label = f"{package['name']} {package['version']} ({package['license']})"
        groups.setdefault(license_text(package), []).append(label)
    sections = [
        'ViceCitySaves desktop third-party notices\n'
        '=========================================\n\n'
        'This list covers the Rust packages in desktop/Cargo.lock, including build\n'
        'tools and dependencies for other targets. Where a choice is offered, this\n'
        'distribution uses the MIT license. The Unicode terms also apply where\n'
        'indicated. Packages with identical notices are grouped together.\n\n'
        'The Rust standard library notices accompany this file in the rust folder.',
    ]
    for terms, packages in groups.items():
        sections.append('\n'.join(packages) + '\n\n' + terms)
    sections.append(f'Microsoft Edge WebView2 SDK (WebView2LoaderStatic.lib, x64)\n{SDK}\n\n'
                    + read(EXTRA / 'WebView2-SDK-LICENSE.txt') + '\n\n' + read(EXTRA / 'WebView2-SDK-NOTICE.txt'))
    return ('\n\n' + '-' * 72 + '\n\n').join(sections) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the checked-in notices are stale.')
    args = parser.parse_args()
    expected = generate()
    if args.check:
        if not NOTICES.is_file() or NOTICES.read_text('utf-8') != expected:
            raise SystemExit('Run python scripts/desktop_notices.py and review the updated desktop notices.')
    else:
        NOTICES.write_text(expected, encoding='utf-8', newline='\n')
