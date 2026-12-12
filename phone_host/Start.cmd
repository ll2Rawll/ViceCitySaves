@echo off
setlocal
cd /d "%~dp0"
echo ViceCitySaves - Private Xbox phone host
echo Use only in your own isolated Windows session.
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -I host.py
if errorlevel 1 goto failed
pause
exit /b 0
:failed
echo Check the messages above and read README.md before restarting.
pause
exit /b 1
