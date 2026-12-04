@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Missing .venv. Extract files directly into KokoroTTS.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" "Kokoro_Dialogue_SAMPLE.py"
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" echo Generation failed. Send the error shown above.
pause
exit /b %RESULT%
