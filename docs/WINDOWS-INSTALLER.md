# Windows installer

The setup executable bundles Python, cryptography, psutil, the editor UI and the save/transfer workers. Users need Windows 10 1809+ or Windows 11 (x64) and a current browser. Windows supplies curl. Platform-specific save transfer and account requirements still apply.

The installer places the application in `%LOCALAPPDATA%\Programs\ViceCitySaves`, creates desktop and Start menu shortcuts, and offers to open the editor. The app opens at `http://127.0.0.1:7283`. Quit through the editor when finished; the desktop service also exits after ten minutes without a page or active job.

User data lives separately in `%LOCALAPPDATA%\ViceCitySaves`. Setup and uninstall never remove it. Upgrading means closing the running app and running the newer setup. Source installations may have existing files in their checkout's `data` folder; keep that folder. This installer does not automatically import source-checkout settings or saves.

Startup errors are recorded in `%LOCALAPPDATA%\ViceCitySaves\logs\startup.log`. If Save Garage or another application occupies the port, close it or launch `ViceCitySaves.exe --port 7284`. Logs rotate after 1 MiB. Save Garage's upstream binary updater cannot replace this fork; use this project's releases to update.

## Build on Windows

Use Python 3.12.10 x64 and Inno Setup 6. The dependency versions are pinned in `packaging/windows/requirements.txt`. Build in a clean checkout so only reviewed source and assets are distributed.

```powershell
py -3.12 -m venv .build-venv
.\.build-venv\Scripts\Activate.ps1
python -m pip install -r packaging\windows\requirements.txt
scripts\build_windows.bat
```

Set `ISCC` to the path of `ISCC.exe` if Inno Setup is installed outside its default directory. Output: `build_out/release/ViceCitySaves-<version>-windows-x64-setup.exe`. The build script also installs and runs the result, reinstalls it, and uninstalls it in temporary folders. Those checks create/remove the test app's user shortcuts and uninstall registration; use a clean build machine, not a computer with an existing installed copy.

The GitHub workflow builds on `windows-2022`, performs launcher/save-engine checks, verifies the actual installer, and attaches the installer, checksum and validation report to a **draft** release for a version tag. Publishing the draft happens after reviewing the successful run. A manual workflow run produces downloadable build artifacts without creating a release.

The test launches the bundled program with Python removed from PATH, uses paths containing spaces and non-ASCII characters, checks the independent-fork marker and packaged resources, loads a transfer worker through the executable, verifies a second launch, imports/edits/exports a synthetic JSAV, and confirms user-data preservation after reinstallation and uninstall. Real console transfer and the Windows browser launch itself still require user-machine testing. No signing certificate is configured; checksums are not publisher signatures.
