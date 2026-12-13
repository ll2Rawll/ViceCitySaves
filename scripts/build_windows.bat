@echo off
setlocal
cd /d "%~dp0.."
rem Use stable Rust (x64 MSVC), Inno Setup 6 and Python 3.12 x64 with:
rem python -m pip install -r packaging\windows\requirements.txt -r packaging\windows\test-requirements.txt
python scripts\audit_ui_controls.py
if errorlevel 1 exit /b 1
python scripts\audit_upstream_engine.py
if errorlevel 1 exit /b 1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\prepare_windows_runtime.ps1
if errorlevel 1 exit /b 1
set "CARGO_TARGET_DIR=%CD%\desktop\target"
rem Link the MSVC runtime into the host so a clean PC needs no VC++ redistributable.
set "CARGO_TARGET_X86_64_PC_WINDOWS_MSVC_RUSTFLAGS=-C target-feature=+crt-static"
cargo build --release --locked --manifest-path desktop\Cargo.toml
if errorlevel 1 exit /b 1
python scripts\desktop_notices.py --check
if errorlevel 1 exit /b 1
python -m PyInstaller packaging\windows\ViceCitySaves.spec --noconfirm --clean --distpath build_out\dist --workpath build_out\work
if errorlevel 1 exit /b 1
rem COLLECT replaces the staging directory, so add the desktop host last.
copy /b /y "desktop\target\release\ViceCitySaves.exe" "build_out\dist\ViceCitySaves\ViceCitySaves.exe"
if errorlevel 1 exit /b 1
set "VCS_VERSION="
for /f "delims=" %%V in ('python -c "import json; print(json.load(open('VICECITYSAVES.json'))['version'])"') do set "VCS_VERSION=%%V"
if not defined VCS_VERSION exit /b 1
if not defined ISCC set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
  echo Install Inno Setup 6 or set ISCC to the path of ISCC.exe.
  exit /b 1
)
"%ISCC%" /DAppVersion=%VCS_VERSION% packaging\windows\installer.iss
if errorlevel 1 exit /b 1
python scripts\check_windows_package.py --installer "build_out\release\ViceCitySaves-%VCS_VERSION%-windows-x64-setup.exe" --desktop "desktop\target\release\ViceCitySaves.exe"
exit /b %errorlevel%
