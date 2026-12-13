# Windows installer

## Update to v1.1.0

Close ViceCitySaves and download **ViceCitySaves-1.1.0-windows-x64-setup.exe** from the [v1.1.0 release](https://github.com/ll2Rawll/ViceCitySaves/releases/tag/v1.1.0). Run setup over your existing installation. You can update directly from v0.9.0. The speaker button beside search mutes the new interface sounds. The installer includes the [Save Garage 1.60.1 engine](UPSTREAM-1.60.1-INTEGRATION.md).

Windows may show an unknown publisher because the installer is unsigned. To check the download, run the following in PowerShell from the download folder and compare the hash to the matching filename in the release's `SHA256SUMS.txt`.

```powershell
Get-FileHash .\ViceCitySaves-1.1.0-windows-x64-setup.exe -Algorithm SHA256
```

## Requirements and data

The setup executable bundles Python, cryptography, psutil, pywebview/pythonnet, the editor UI and the save/transfer workers. Users need Windows 10 1809+ or Windows 11 (x64). The desktop host embeds the existing editor using Microsoft WebView2. Windows supplies curl and .NET Framework; setup installs WebView2 automatically when it is missing, using a Microsoft-signed bootstrapper. That first-time component installation needs internet access. Platform-specific save transfer and account requirements still apply.

The installer places the application in `%LOCALAPPDATA%\Programs\ViceCitySaves`, creates desktop and Start menu shortcuts, and offers to open the editor. The app opens in a dedicated window with its own taskbar entry, native file dialogs, and minimize/maximize/close controls. It selects an available loopback port and authenticates its embedded page with a random session token. It does not launch a browser to display the editor. External documentation and account sign-in links use the user's normal browser.

Opening the shortcut again activates the existing window. Closing checks for active operations and unsaved changes; after closing, the owned service stops. A Windows job object and a stdin lifeline also terminate the service if its desktop host crashes. The WebView2 profile is stored in `%LOCALAPPDATA%\ViceCitySaves\webview`.

User data lives separately in `%LOCALAPPDATA%\ViceCitySaves`. Setup and uninstall never remove it. Upgrading means closing the running app and running the newer setup. Source installations may have existing files in their checkout's `data` folder; keep that folder. This installer does not automatically import source-checkout settings or saves.

Startup errors are recorded in `%LOCALAPPDATA%\ViceCitySaves\logs\startup.log`. Logs rotate after 1 MiB. Save Garage's upstream binary updater cannot replace this fork; use this project's releases to update. For a manual headless service only, use `ViceCitySaves.exe --no-browser --port 7284`; normal desktop launches choose their own port.

## Build on Windows

Use Python 3.12.10 x64 and Inno Setup 6. The dependency versions are pinned in `packaging/windows/requirements.txt`. Build in a clean checkout so only reviewed source and assets are distributed.

```powershell
py -3.12 -m venv .build-venv
.\.build-venv\Scripts\Activate.ps1
python -m pip install -r packaging\windows\requirements.txt -r packaging\windows\test-requirements.txt
scripts\build_windows.bat
```

Set `ISCC` to the path of `ISCC.exe` if Inno Setup is installed outside its default directory. Output: `build_out/release/ViceCitySaves-<version>-windows-x64-setup.exe`. The build script also installs and runs the result, reinstalls it, and uninstalls it in temporary folders. Those checks create/remove the test app's user shortcuts and uninstall registration; use a clean build machine, not a computer with an existing installed copy.

The GitHub workflow builds on `windows-2022`, performs launcher/save-engine checks, verifies the actual installer, and attaches the installer, checksum and validation report to a **draft** release for a version tag. Publishing the draft happens after reviewing the successful run. A manual workflow run produces downloadable build artifacts without creating a release.

The checks use paths containing spaces and non-ASCII characters and remove Python from PATH. They exercise the actual native window, embedded WebView2 page, file import, synthetic edit, Windows Save As dialog, duplicate launch, normal close, and forced desktop termination. A separate service check verifies workers and byte-level import/edit/export. Reinstallation and uninstall checks verify user-data preservation. The test-only WebView2 debugging port is supplied through the test process environment; production launches do not enable debugging. A screenshot and validation JSON are attached to the release. Physical-console transfers still require separate testing. No signing certificate is configured; checksums are not publisher signatures.

Third-party package metadata and license files are retained in the bundle, alongside the project's original attribution, NOTICE and LICENSE. The build verifies the Microsoft bootstrapper's Authenticode signature before including it.
