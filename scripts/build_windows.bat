@echo off
setlocal
cd /d "%~dp0.."
rem Build in a dedicated Python 3.12 x64 environment with:
rem python -m pip install -r packaging\windows\requirements.txt
python scripts\audit_ui_controls.py
if errorlevel 1 exit /b 1
python scripts\audit_upstream_engine.py
if errorlevel 1 exit /b 1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\prepare_windows_runtime.ps1
if errorlevel 1 exit /b 1
python -m PyInstaller packaging\windows\ViceCitySaves.spec --noconfirm --clean --distpath build_out\dist --workpath build_out\work
if errorlevel 1 exit /b 1
for /f "delims=" %%V in ('python -c "import json; print(json.load(open('VICECITYSAVES.json'))['version'])"') do set "VCS_VERSION=%%V"
if not defined ISCC set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
  echo Install Inno Setup 6 or set ISCC to the path of ISCC.exe.
  exit /b 1
)
"%ISCC%" /DAppVersion=%VCS_VERSION% packaging\windows\installer.iss
if errorlevel 1 exit /b 1
python scripts\check_windows_package.py --installer "build_out\release\ViceCitySaves-%VCS_VERSION%-windows-x64-setup.exe"
exit /b %errorlevel%
