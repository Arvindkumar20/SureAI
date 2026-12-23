@echo off
cd /d "%~dp0"
echo Starting SureAI...
if exist "venv\Scripts\python.exe" (
  "venv\Scripts\python.exe" launcher.py
) else (
  python launcher.py
)

if errorlevel 1 (
  echo.
  echo SureAI exited with an error.
  pause
)
