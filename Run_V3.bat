@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Missing .venv. Extract these files directly into KokoroTTS.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" "Gym_Listening_V3.py" %*
if errorlevel 1 pause
