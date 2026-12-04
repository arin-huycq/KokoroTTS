@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" goto setup
if not exist ".setup_complete" goto setup
if not exist "kokoro-v1.0.onnx" goto setup
if not exist "voices-v1.0.bin" goto setup
goto launch
:setup
call "%~dp0setup.bat"
if errorlevel 1 exit /b 1
:launch
".venv\Scripts\python.exe" "Gym_Listening_V3.py" %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" (
  echo Application failed. Read the error above. Try running setup.bat again.
  pause
)
exit /b %RESULT%
