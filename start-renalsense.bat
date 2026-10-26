@echo off
rem Starts RenalSense (website and server) and opens it in the browser.
cd /d "%~dp0"
set PY=python
if exist "%USERPROFILE%\.venvs\fyp-ckd\Scripts\python.exe" set PY="%USERPROFILE%\.venvs\fyp-ckd\Scripts\python.exe"
if not exist "frontend\dist\index.html" (
  echo Building the website...
  pushd frontend && call npm ci && call npm run build && popd
)
start "" http://localhost:8000
%PY% backend\run.py
pause
